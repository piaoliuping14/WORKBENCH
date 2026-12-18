---
title: 项目总览
---

# 项目实战

这里收录基于 STM32F103 完成的真实软硬件项目，包含电路/外设分配、状态机与控制算法复盘：

- **[STM32 可编程多功能手表](/topics/projects/stm32-watch)**：自画立创 PCB + 8 合 1 OLED 滑动菜单（RTC、电量监测、秒表、MPU6050 姿态与水平仪、DHT11 温湿度、触摸表情、小恐龙游戏）。
- **[STM32 自动启摆倒立摆](/topics/projects/inverted-pendulum)**：TIM1 1ms 调度 + 串级双环 PID（5ms 角度内环 / 40ms 位置外环）+ 40ms 三点拐点检测自动启摆状态机 + 4 路电位器在线调参。
