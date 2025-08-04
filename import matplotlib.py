import numpy as np
import matplotlib.pyplot as plt

# Параметры
R1 = 1000
R2 = 1000
C1 = 10e-9
L1 = 100e-6

# Диапазон частот (в Гц)
frequencies = np.logspace(1, 6, 1000)  # от 10 Гц до 1 МГц
omega = 2 * np.pi * frequencies

# Расчёт импеданса параллельного соединения R2 || C1
Z_p = R2 / (1 + 1j * omega * R2 * C1)

# Общий импеданс
Z_total = R1 + Z_p + 1j * omega * L1

# Коэффициент передачи
H = (1j * omega * L1) / Z_total

# АЧХ — модуль H
magnitude = np.abs(H)

# ФЧХ — фаза H в радианах и градусах
phase_rad = np.angle(H)
phase_deg = np.degrees(phase_rad)

# Построение графиков
plt.figure(figsize=(14, 6))

# АЧХ
plt.subplot(1, 2, 1)
plt.semilogx(frequencies, magnitude, color='blue')
plt.title('АЧХ (Амплитудно-частотная характеристика)')
plt.xlabel('Частота, Гц')
plt.ylabel('|H(jω)|')
plt.grid(True)

# ФЧХ
plt.subplot(1, 2, 2)
plt.semilogx(frequencies, phase_deg, color='green')
plt.title('ФЧХ (Фазочастотная характеристика)')
plt.xlabel('Частота, Гц')
plt.ylabel('Фаза, градусы')
plt.grid(True)

plt.tight_layout()
plt.show()