import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from mcp_server import (
    _chip_model_matches,
    format_search_results,
    query_collection,
    summarize_manuals_from_collection,
)
from scripts.ingest_pdf import (
    ManualChunk,
    chunk_text,
    detect_chapter,
    extract_pdf_chunks,
    infer_chip_model,
    ingest_chunks_to_chroma,
    ingest_directory,
    make_chunk_id,
)


class FakeCollection:
    def __init__(self):
        self.last_query_kwargs = None
        self.upserted = []

    def upsert(self, ids, documents, metadatas):
        self.upserted.append((ids, documents, metadatas))

    def query(self, **kwargs):
        self.last_query_kwargs = kwargs
        return {
            "documents": [
                [
                    "TIM3_CH1/TIM3_CH2 can be remapped to PB4/PB5 via AFIO_MAPR[11:10] = 10.",
                    "TIM3_PSC is a 16-bit prescaler register at offset 0x28.",
                ]
            ],
            "metadatas": [
                [
                    {
                        "file_name": "RM0008_STM32F103.pdf",
                        "page_number": 184,
                        "chapter": "9.3.7 Timer alternate function remapping",
                        "chip_model": "STM32F103",
                    },
                    {
                        "file_name": "RM0008_STM32F103.pdf",
                        "page_number": 418,
                        "chapter": "15.4.11 TIMx prescaler (TIMx_PSC)",
                        "chip_model": "STM32F103",
                    },
                ]
            ],
            "distances": [[0.1823, 0.2941]],
        }

    def get(self, include=None):
        return {
            "metadatas": [
                {"file_name": "RM0008_STM32F103.pdf", "page_number": 184, "chip_model": "STM32F103"},
                {"file_name": "RM0008_STM32F103.pdf", "page_number": 418, "chip_model": "STM32F103"},
                {"file_name": "DS5319_STM32F103x8.pdf", "page_number": 12, "chip_model": "STM32F103"},
            ]
        }


class TestIngestHelpers(unittest.TestCase):
    def test_infer_chip_model_from_filename_and_text(self):
        self.assertEqual(infer_chip_model("RM0008_stm32f103.pdf"), "STM32F103")
        self.assertEqual(infer_chip_model("reference_manual.pdf", "Applies to STM32H743 devices"), "STM32H743")
        self.assertEqual(infer_chip_model("unknown.pdf", "no chip mentioned"), "STM32_GENERIC")

    def test_detect_chapter(self):
        sample = "Some intro text\n15.4.11 TIMx prescaler (TIMx_PSC)\nReset value: 0x0000"
        self.assertEqual(detect_chapter(sample), "15.4.11 TIMx prescaler (TIMx_PSC)")
        self.assertEqual(detect_chapter("plain body text", "Chapter 9 GPIO"), "Chapter 9 GPIO")

    def test_chunk_text_edge_cases(self):
        self.assertEqual(chunk_text("   \n\n  "), [])
        self.assertEqual(chunk_text("Short text"), ["Short text"])

    def test_chunk_text_overlap_and_bounds(self):
        lines = [f"Register bit {i}: reserved or control field description." for i in range(40)]
        text = "\n".join(lines)
        chunks = chunk_text(text, chunk_size=700, overlap=100)
        self.assertGreater(len(chunks), 2)
        for ch in chunks:
            self.assertLessEqual(len(ch), 750)
        self.assertTrue(any(line in chunks[1] for line in chunks[0].splitlines()[-3:]))

    def test_make_chunk_id_deterministic(self):
        id1 = make_chunk_id("RM0008.pdf", 10, 0, "TIM3 remap")
        id2 = make_chunk_id("RM0008.pdf", 10, 0, "TIM3 remap")
        self.assertEqual(id1, id2)

    def test_ingest_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            docs_dir = Path(tmp) / "docs"
            db_dir = Path(tmp) / "db"
            docs_dir.mkdir()
            self.assertEqual(ingest_directory(docs_dir, db_dir), 0)

    def test_extract_pdf_chunks_with_mocked_fitz(self):
        page1 = MagicMock()
        page1.get_text.return_value = "1.1 Overview\nSTM32F407 reference manual."
        page2 = MagicMock()
        page2.get_text.return_value = "   "
        mock_doc = MagicMock()
        mock_doc.__len__.return_value = 2
        pages = [page1, page2]
        mock_doc.__getitem__.side_effect = lambda idx: pages[idx]

        fake_fitz = types.SimpleNamespace(open=MagicMock(return_value=mock_doc))
        with patch.dict(sys.modules, {"pymupdf": fake_fitz, "fitz": fake_fitz}):
            chunks = extract_pdf_chunks(Path("RM0090_STM32F407.pdf"))

        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].chip_model, "STM32F407")
        self.assertEqual(chunks[0].page_number, 1)
        self.assertEqual(chunks[0].chapter, "1.1 Overview")
        mock_doc.close.assert_called_once()

    def test_ingest_chunks_to_chroma_with_mocked_chromadb(self):
        fake_col = FakeCollection()
        fake_client = MagicMock()
        fake_client.get_or_create_collection.return_value = fake_col

        fake_chromadb = types.ModuleType("chromadb")
        fake_chromadb.PersistentClient = MagicMock(return_value=fake_client)
        fake_utils = types.ModuleType("chromadb.utils")
        fake_ef = types.ModuleType("chromadb.utils.embedding_functions")
        fake_ef.SentenceTransformerEmbeddingFunction = MagicMock(return_value=object())
        fake_utils.embedding_functions = fake_ef
        fake_chromadb.utils = fake_utils

        sample_chunks = [
            ManualChunk("id1", "TIM3 text", "RM0008.pdf", 184, "9.3.7", "STM32F103"),
            ManualChunk("id2", "TIM3 psc", "RM0008.pdf", 418, "15.4.11", "STM32F103"),
        ]

        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(
                sys.modules,
                {
                    "chromadb": fake_chromadb,
                    "chromadb.utils": fake_utils,
                    "chromadb.utils.embedding_functions": fake_ef,
                },
            ):
                count = ingest_chunks_to_chroma(sample_chunks, Path(tmp) / "db", batch_size=1)

        self.assertEqual(count, 2)
        self.assertEqual(len(fake_col.upserted), 2)


class TestMcpServerHelpers(unittest.TestCase):
    def test_query_collection_with_chip_filter_and_clamping(self):
        fake = FakeCollection()
        out = query_collection(fake, "TIM3 PWM remapping", chip_model="stm32f103", top_k=99)
        self.assertEqual(fake.last_query_kwargs["where"], {"chip_model": "STM32F103"})
        self.assertEqual(fake.last_query_kwargs["n_results"], 15)
        self.assertIn("RM0008_STM32F103.pdf", out)
        self.assertIn("Page 184", out)
        self.assertIn("PB4/PB5", out)

        query_collection(fake, "TIM3", top_k=0)
        self.assertEqual(fake.last_query_kwargs["n_results"], 1)

    def test_query_collection_empty_query(self):
        fake = FakeCollection()
        self.assertEqual(query_collection(fake, "   "), "Query must not be empty.")

    def test_summarize_manuals_from_collection(self):
        fake = FakeCollection()
        summary = summarize_manuals_from_collection(fake)
        self.assertIn("RM0008_STM32F103.pdf | chip=STM32F103 | chunks=2 | max_page=418", summary)
        self.assertIn("DS5319_STM32F103x8.pdf | chip=STM32F103 | chunks=1 | max_page=12", summary)

    def test_format_empty_results(self):
        self.assertIn("No matching", format_search_results({"documents": [[]], "metadatas": [[]]}))

    def test_chip_model_wildcard_family_match(self):
        self.assertTrue(_chip_model_matches("STM32F10XXX", "STM32F103"))
        self.assertTrue(_chip_model_matches("STM32F103", "STM32F103C8"))
        self.assertFalse(_chip_model_matches("STM32F407", "STM32F103"))


if __name__ == "__main__":
    unittest.main()
