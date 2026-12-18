<script setup lang="ts">
import { computed, ref } from 'vue'
import { Activity, Cpu, SlidersHorizontal } from 'lucide-vue-next'

type Tab = 'timer' | 'pwm' | 'resistor'
const activeTab = ref<Tab>('timer')

// --- 1. Timer PSC / ARR ---
const timerClkMHz = ref<number>(72)
const targetMode = ref<'freq' | 'period'>('freq')
const targetFreqHz = ref<number>(1000)
const targetPeriodMs = ref<number>(1)
const timerBits = ref<16 | 32>(16)

interface TimerCandidate {
  psc: number
  arr: number
  actualFreq: number
  errorPct: number
}

function safeNum(val: unknown, fallback: number, min = -Infinity): number {
  const n = typeof val === 'number' ? val : Number(val)
  if (!Number.isFinite(n)) return fallback
  return Math.max(min, n)
}

const timerResults = computed(() => {
  const fClk = safeNum(timerClkMHz.value, 72, 0.001) * 1_000_000
  const fTarget =
    targetMode.value === 'freq'
      ? safeNum(targetFreqHz.value, 1000, 0.001)
      : 1000 / safeNum(targetPeriodMs.value, 1, 0.0001)

  const totalTicks = fClk / fTarget
  const maxArr = timerBits.value === 16 ? 65536 : 4294967296

  if (!Number.isFinite(totalTicks) || totalTicks < 1) {
    return { fTarget, best: null as TimerCandidate | null, candidates: [] as TimerCandidate[] }
  }

  const candidates: TimerCandidate[] = []
  const minPscDiv = Math.max(1, Math.ceil(totalTicks / maxArr))
  const maxPscDiv = Math.min(65536, Math.max(minPscDiv, Math.floor(totalTicks)))

  const tried = new Set<number>()
  for (let div = minPscDiv; div <= Math.min(maxPscDiv, minPscDiv + 600); div++) {
    tried.add(div)
  }
  // Exact factor search for common clock multiples & low frequencies
  const roundedTicks = Math.round(totalTicks)
  for (const clean of [1, 2, 4, 8, 10, 36, 72, 84, 100, 168, 200, 360, 480, 720, 1000, 3600, 7200, 8400, 10000, 36000, 60000]) {
    if (clean >= minPscDiv && clean <= maxPscDiv) tried.add(clean)
  }
  const stride = Math.max(1, Math.floor((maxPscDiv - minPscDiv) / 500))
  for (let div = minPscDiv; div <= maxPscDiv; div += stride) {
    tried.add(div)
    if (roundedTicks % div === 0) tried.add(div)
  }

  for (const pscDiv of tried) {
    const arrDiv = Math.round(totalTicks / pscDiv)
    if (arrDiv < 1 || arrDiv > maxArr) continue
    const actualFreq = fClk / (pscDiv * arrDiv)
    const errorPct = ((actualFreq - fTarget) / fTarget) * 100
    candidates.push({
      psc: pscDiv - 1,
      arr: arrDiv - 1,
      actualFreq,
      errorPct
    })
  }

  candidates.sort((a, b) => Math.abs(a.errorPct) - Math.abs(b.errorPct) || a.psc - b.psc)
  const top = candidates.slice(0, 5)
  return {
    fTarget,
    best: top[0] ?? null,
    candidates: top
  }
})

// --- 2. PWM ---
const pwmClkMHz = ref<number>(72)
const pwmPsc = ref<number>(71)
const pwmArr = ref<number>(999)
const pwmDutyPct = ref<number>(50)

const pwmResult = computed(() => {
  const fClk = safeNum(pwmClkMHz.value, 72, 0.001) * 1_000_000
  const pscDiv = Math.max(1, Math.floor(safeNum(pwmPsc.value, 71, 0)) + 1)
  const arrDiv = Math.max(1, Math.floor(safeNum(pwmArr.value, 999, 1)) + 1)
  const freq = fClk / (pscDiv * arrDiv)
  const clampedDuty = Math.min(100, safeNum(pwmDutyPct.value, 50, 0))
  const ccr = Math.round((clampedDuty / 100) * arrDiv)
  const actualDuty = (ccr / arrDiv) * 100
  const resolutionBits = Math.log2(arrDiv)
  return { freq, ccr, actualDuty, resolutionBits }
})

// --- 3. ADC Divider & LED Resistor ---
const divVin = ref<number>(12)
const divR1 = ref<number>(10)
const divR2 = ref<number>(3.3)
const adcVref = ref<number>(3.3)

const E24_BASE = [
  1.0, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2.0, 2.2, 2.4, 2.7, 3.0,
  3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1
]

function nearestE24(ohms: number): number {
  if (ohms <= 0 || !Number.isFinite(ohms)) return 0
  const exp = Math.floor(Math.log10(ohms))
  const norm = ohms / Math.pow(10, exp)
  let best = E24_BASE[0]
  let bestDiff = Math.abs(norm - best)
  for (const v of E24_BASE) {
    const diff = Math.abs(norm - v)
    if (diff < bestDiff) {
      bestDiff = diff
      best = v
    }
  }
  return Number((best * Math.pow(10, exp)).toPrecision(3))
}

const dividerResult = computed(() => {
  const vin = safeNum(divVin.value, 0, 0)
  const r1 = safeNum(divR1.value, 10, 0.001)
  const r2 = safeNum(divR2.value, 3.3, 0.001)
  const vref = safeNum(adcVref.value, 3.3, 0.1)
  const vout = vin * (r2 / (r1 + r2))
  const maxSafeVin = vref * ((r1 + r2) / r2)
  const adc12Bit = Math.min(4095, Math.max(0, Math.round((vout / vref) * 4095)))
  const currentMa = vin / (r1 + r2)
  const overVoltage = vout > vref
  return { vout, maxSafeVin, adc12Bit, currentMa, overVoltage }
})

const ledVcc = ref<number>(3.3)
const ledVf = ref<number>(2.0)
const ledIfMa = ref<number>(10)

const ledResult = computed(() => {
  const vcc = safeNum(ledVcc.value, 3.3, 0)
  const vf = safeNum(ledVf.value, 2.0, 0)
  const ifMa = safeNum(ledIfMa.value, 10, 0.1)
  const vDrop = Math.max(0, vcc - vf)
  const iA = ifMa / 1000
  const exactR = vDrop / iA
  const stdR = nearestE24(exactR)
  const actualIfMa = stdR > 0 ? (vDrop / stdR) * 1000 : 0
  const powerMw = vDrop * (actualIfMa / 1000) * 1000
  return { exactR, stdR, actualIfMa, powerMw }
})
</script>

<template>
  <div class="stm32-calc">
    <div class="calc-tabs">
      <button
        class="tool-btn"
        :class="{ primary: activeTab === 'timer' }"
        @click="activeTab = 'timer'"
      >
        <Cpu :size="14" :stroke-width="1.6" />
        <span>定时器</span>
      </button>
      <button
        class="tool-btn"
        :class="{ primary: activeTab === 'pwm' }"
        @click="activeTab = 'pwm'"
      >
        <Activity :size="14" :stroke-width="1.6" />
        <span>PWM 占空比</span>
      </button>
      <button
        class="tool-btn"
        :class="{ primary: activeTab === 'resistor' }"
        @click="activeTab = 'resistor'"
      >
        <SlidersHorizontal :size="14" :stroke-width="1.6" />
        <span>分压与限流</span>
      </button>
    </div>

    <!-- Tab 1: Timer -->
    <div v-if="activeTab === 'timer'" class="tool-panel">
      <div class="tool-grid">
        <div class="tool-field">
          <label>时钟频率 (MHz)</label>
          <input v-model.number="timerClkMHz" type="number" step="1" min="0.1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>约束模式</label>
          <select v-model="targetMode" class="tool-select">
            <option value="freq">目标频率 (Hz)</option>
            <option value="period">目标周期 (ms)</option>
          </select>
        </div>
        <div v-if="targetMode === 'freq'" class="tool-field">
          <label>目标频率 (Hz)</label>
          <input v-model.number="targetFreqHz" type="number" step="1" min="0.01" class="tool-input" />
        </div>
        <div v-else class="tool-field">
          <label>目标周期 (ms)</label>
          <input v-model.number="targetPeriodMs" type="number" step="0.1" min="0.001" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>计数器位宽</label>
          <select v-model.number="timerBits" class="tool-select">
            <option :value="16">16-bit</option>
            <option :value="32">32-bit</option>
          </select>
        </div>
      </div>

      <div v-if="timerResults.best" class="result-section">
        <div class="tool-grid">
          <div class="tool-stat-box">
            <div class="tool-stat-label">PSC</div>
            <div class="tool-stat-value accent">{{ timerResults.best.psc }}</div>
          </div>
          <div class="tool-stat-box">
            <div class="tool-stat-label">ARR</div>
            <div class="tool-stat-value accent">{{ timerResults.best.arr }}</div>
          </div>
          <div class="tool-stat-box">
            <div class="tool-stat-label">实际频率</div>
            <div class="tool-stat-value">{{ timerResults.best.actualFreq.toFixed(3) }} Hz</div>
          </div>
          <div class="tool-stat-box">
            <div class="tool-stat-label">相对误差</div>
            <div class="tool-stat-value">{{ timerResults.best.errorPct.toFixed(4) }}%</div>
          </div>
        </div>

        <div class="sub-heading mono-eyebrow">备选组合（前 5 组）</div>
        <table class="calc-table">
          <thead>
            <tr>
              <th>PSC</th>
              <th>ARR</th>
              <th>实际频率 (Hz)</th>
              <th>误差 (%)</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(c, idx) in timerResults.candidates" :key="idx">
              <td class="tabular"><code>{{ c.psc }}</code></td>
              <td class="tabular"><code>{{ c.arr }}</code></td>
              <td class="tabular">{{ c.actualFreq.toFixed(3) }}</td>
              <td class="tabular">{{ c.errorPct.toFixed(4) }}%</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div v-else class="warn-box">
        当前时钟与位宽范围内无有效整数解。
      </div>
    </div>

    <!-- Tab 2: PWM -->
    <div v-if="activeTab === 'pwm'" class="tool-panel">
      <div class="tool-grid">
        <div class="tool-field">
          <label>时钟频率 (MHz)</label>
          <input v-model.number="pwmClkMHz" type="number" step="1" min="0.1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>PSC</label>
          <input v-model.number="pwmPsc" type="number" step="1" min="0" max="65535" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>ARR</label>
          <input v-model.number="pwmArr" type="number" step="1" min="1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>占空比 (%)</label>
          <input v-model.number="pwmDutyPct" type="number" step="0.5" min="0" max="100" class="tool-input" />
        </div>
      </div>

      <div class="result-section tool-grid">
        <div class="tool-stat-box">
          <div class="tool-stat-label">输出频率</div>
          <div class="tool-stat-value accent">{{ pwmResult.freq.toFixed(2) }} Hz</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">CCR</div>
          <div class="tool-stat-value accent">{{ pwmResult.ccr }}</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">实际占空比</div>
          <div class="tool-stat-value">{{ pwmResult.actualDuty.toFixed(2) }}%</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">有效分辨率</div>
          <div class="tool-stat-value">{{ pwmResult.resolutionBits.toFixed(1) }} bit</div>
        </div>
      </div>
    </div>

    <!-- Tab 3: Resistor -->
    <div v-if="activeTab === 'resistor'" class="tool-panel">
      <div class="mono-eyebrow" style="margin-bottom: 0.85rem">ADC DIVIDER · 电阻分压</div>
      <div class="tool-grid">
        <div class="tool-field">
          <label>Vin (V)</label>
          <input v-model.number="divVin" type="number" step="0.1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>R1 (kΩ)</label>
          <input v-model.number="divR1" type="number" step="0.1" min="0.01" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>R2 (kΩ)</label>
          <input v-model.number="divR2" type="number" step="0.1" min="0.01" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>Vref (V)</label>
          <input v-model.number="adcVref" type="number" step="0.1" min="1" class="tool-input" />
        </div>
      </div>

      <div class="result-section tool-grid">
        <div class="tool-stat-box">
          <div class="tool-stat-label">Vout</div>
          <div
            class="tool-stat-value"
            :class="{ accent: !dividerResult.overVoltage }"
            :style="{ color: dividerResult.overVoltage ? '#b91c1c' : '' }"
          >
            {{ dividerResult.vout.toFixed(3) }} V
          </div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">12-bit RAW</div>
          <div class="tool-stat-value">{{ dividerResult.adc12Bit }}</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">安全上限 Vin</div>
          <div class="tool-stat-value">{{ dividerResult.maxSafeVin.toFixed(2) }} V</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">静态电流</div>
          <div class="tool-stat-value">{{ dividerResult.currentMa.toFixed(3) }} mA</div>
        </div>
      </div>
      <div v-if="dividerResult.overVoltage" class="warn-box">
        Vout ({{ dividerResult.vout.toFixed(2) }} V) 超出 ADC 参考上限 ({{ adcVref }} V)。
      </div>

      <div class="divider-line"></div>

      <div class="mono-eyebrow" style="margin-bottom: 0.85rem">CURRENT LIMIT · 限流电阻</div>
      <div class="tool-grid">
        <div class="tool-field">
          <label>Vcc (V)</label>
          <input v-model.number="ledVcc" type="number" step="0.1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>Vf (V)</label>
          <input v-model.number="ledVf" type="number" step="0.1" class="tool-input" />
        </div>
        <div class="tool-field">
          <label>If (mA)</label>
          <input v-model.number="ledIfMa" type="number" step="1" min="0.1" class="tool-input" />
        </div>
      </div>

      <div class="result-section tool-grid">
        <div class="tool-stat-box">
          <div class="tool-stat-label">理论阻值</div>
          <div class="tool-stat-value">{{ ledResult.exactR.toFixed(1) }} Ω</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">E24 标准值</div>
          <div class="tool-stat-value accent">{{ ledResult.stdR }} Ω</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">实际电流</div>
          <div class="tool-stat-value">{{ ledResult.actualIfMa.toFixed(2) }} mA</div>
        </div>
        <div class="tool-stat-box">
          <div class="tool-stat-label">功耗</div>
          <div class="tool-stat-value">{{ ledResult.powerMw.toFixed(1) }} mW</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.calc-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 1.25rem;
}

.result-section {
  margin-top: 1.25rem;
}

.sub-heading {
  margin: 1.5rem 0 0.65rem;
}

.calc-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.86rem;
}

.calc-table th,
.calc-table td {
  padding: 0.55rem 0.65rem;
  border-bottom: 1px solid var(--mono-hairline);
  text-align: left;
}

.calc-table th {
  font-weight: 500;
  color: var(--vp-c-text-3);
  font-size: 0.76rem;
  letter-spacing: 0.04em;
}

.divider-line {
  height: 1px;
  background: var(--mono-hairline);
  margin: 1.75rem 0 1.35rem;
}

.warn-box {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  border-radius: 4px;
  background: rgba(185, 28, 28, 0.08);
  border: 1px solid rgba(185, 28, 28, 0.28);
  color: #b91c1c;
  font-size: 0.85rem;
}
</style>
