# Fase 0 - Verificar que PyTorch ve tu GPU y comparar velocidad GPU vs CPU
import time
import torch

print("Versión de PyTorch:", torch.__version__)
print("¿CUDA disponible?:", torch.cuda.is_available())

if not torch.cuda.is_available():
    raise SystemExit("❌ PyTorch no detecta la GPU. Revisa drivers / instalación.")

gpu = torch.cuda.get_device_properties(0)
print("GPU:", gpu.name)
print(f"VRAM: {gpu.total_memory / 1024**3:.1f} GB")
print("Soporta bf16:", torch.cuda.is_bf16_supported())

# Una red neuronal es, en el fondo, MUCHAS multiplicaciones de matrices.
# Medimos cuánto tarda cada dispositivo en hacer una grande.
N = 4096
def medir(device, repeticiones):
    a = torch.randn(N, N, device=device)
    b = torch.randn(N, N, device=device)
    a @ b  # calentamiento
    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.time()
    for _ in range(repeticiones):
        c = a @ b
    if device == "cuda":
        torch.cuda.synchronize()
    return (time.time() - t0) / repeticiones

t_cpu = medir("cpu", 3)
t_gpu = medir("cuda", 50)
print(f"\nMultiplicar dos matrices {N}x{N}:")
print(f"  CPU: {t_cpu*1000:.1f} ms")
print(f"  GPU: {t_gpu*1000:.1f} ms")
print(f"  👉 La GPU es ~{t_cpu/t_gpu:.0f}x más rápida")
print("\n✅ Todo listo para entrenar llm-cajos")
