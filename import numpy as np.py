import numpy as np
import matplotlib.pyplot as plt

# Параметры сигнала
t = np.linspace(0, 2*np.pi*1e-5, 1000)  # Один период (2π/ω)
omega = 1e5  # Угловая частота (рад/с)
e_t = 5 * np.cos(omega * t)  # Входное напряжение (В)
i_t = 0.109 * np.cos(omega * t - np.radians(81.2))  # Выходной ток (мА)

# Создаем фигуру с двумя подграфиками
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))

# График напряжения
ax1.plot(t * 1e6, e_t, label='$e(t) = 5\cos(10^5t)$ (В)', color='blue')
ax1.set_xlabel('Время (мкс)')
ax1.set_ylabel('Напряжение (В)')
ax1.set_title('Входное напряжение')
ax1.grid(True)
ax1.legend()

# График тока
ax2.plot(t * 1e6, i_t, label='$i(t) = 0.109\cos(10^5t - 81.2°)$ (мА)', color='red')
ax2.set_xlabel('Время (мкс)')
ax2.set_ylabel('Ток (мА)')
ax2.set_title('Выходной ток')
ax2.grid(True)
ax2.legend()

plt.tight_layout()
plt.show()