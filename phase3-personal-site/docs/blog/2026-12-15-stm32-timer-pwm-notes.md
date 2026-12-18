---
title: STM32 定时器 PSC 与 ARR 配参速查
date: 2026-12-15
category: 硬件
tags:
  - 嵌入式
  - STM32
summary: 梳理通用定时器频率公式、16/32 位计数器边界，以及整数解与 PWM 分辨率的取舍。
---

# STM32 定时器 PSC 与 ARR 配参速查

在配置 STM32 定时器（如 `TIM2`、`TIM3`）产生固定周期中断或 PWM 波形时，核心公式非常简洁：

$$
f_{\text{out}} = \frac{f_{\text{TIM\_CLK}}}{(\text{PSC} + 1) \times (\text{ARR} + 1)}
$$

其中：
- `PSC`（Prescaler）是 16 位预分频器，取值范围 `0 ~ 65535`；
- `ARR`（Auto-Reload Register）在多数通用定时器中为 16 位（`0 ~ 65535`），在 `TIM2`/`TIM5` 中可达 32 位。

## 常见实战技巧

1. **优先让分频后时钟为整 MHz 或整 kHz**：例如 72 MHz 主频下设 `PSC = 71`，计数时钟恰好为 1 MHz（1 us/tick），此时 `ARR = 999` 即为精确 1 ms（1 kHz）。
2. **PWM 分辨率与频率的权衡**：`ARR` 越大，占空比调节步进越精细（有效分辨率 $\log_2(\text{ARR}+1)$ bit），但最大输出频率会相应降低。

可以直接使用本站实验室的 **[STM32 硬件计算器](/lab/stm32-calc)** 自动求最优整数解。
