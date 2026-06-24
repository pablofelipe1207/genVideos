# Generador Automático de Vídeos para YouTube

Sistema de automatización que combina imágenes de Google Slides con guiones de texto para producir vídeos horizontales (1920x1080) con voz en off IA y subtítulos dinámicos.

---

## Requisitos del Sistema

- **SO:** Ubuntu 24.04+ (probado en Ubuntu con GNOME)
- **GPU:** NVIDIA con 24 GB VRAM (RTX 3090/4090/5080)
- **RAM:** 32 GB
- **CPU:** AMD Ryzen 5 9600X o superior
- **Dependencias del sistema:**
  ```bash
  sudo apt update && sudo apt install -y python3-venv ffmpeg imagemagick
  ```

---

## Instalación

### 1. Clonar o copiar el proyecto

```bash
cd ~/Documentos
# Si tienes el proyecto comprimido:
# tar -xzf proyecto_videos.tar.gz
cd proyecto_videos
```

### 2. Crear y activar el entorno virtual

```bash
python3 -m venv env
source env/bin/activate
```

### 3. Instalar dependencias de Python

```bash
pip install kokoro-onnx soundfile moviepy==1.0.3 decorator numpy pillow
```

### 4. Descargar modelos de IA (si no están presentes)

Los modelos deben estar en la raíz del proyecto:

- `kokoro-v1.0.onnx` — Modelo ONNX de Kokoro TTS
- `voices-v1.0.bin` — Archivo de voces

Descarga desde: https://github.com/thewh1teagle/kokoro-onnx/releases

```bash
wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/v0.4.6/kokoro-v1.0.onnx
wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/v0.4.6/voices-v1.0.bin
```

### 5. Verificar fuentes del sistema

El script necesita una tipografía bold para subtítulos. Verifica que exista:

```bash
ls /usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf
# Si no existe, instala:
sudo apt install -y fonts-liberation
```

---

## Estructura del Proyecto

```
proyecto_videos/
├── generador.py          # Script principal
├── kokoro-v1.0.onnx      # Modelo de voz IA
├── voices-v1.0.bin       # Archivo de voces
├── env/                  # Entorno virtual Python
├── diapositivas/         # Imágenes PNG (1920x1080)
│   ├── slide_1.png
│   ├── slide_2.png
│   └── slide_N.png
├── scripts/              # Guiones en texto plano
│   ├── script_1.txt
│   ├── script_2.txt
│   └── script_N.txt
└── salida/               # Vídeos MP4 generados
    ├── youtube_video_1.mp4
    ├── youtube_video_2.mp4
    └── youtube_video_N.mp4
```

---

## Uso

### 1. Preparar los archivos de entrada

- **Diapositivas:** Exporta desde Google Slides como PNG horizontales (1920x1080). Nómbralas `slide_1.png`, `slide_2.png`, etc.
- **Scripts:** Crea archivos `.txt` con el guion en inglés que la IA narrará. Nómbralas `script_1.txt`, `script_2.txt`, etc.

> IMPORTANTE: El índice numérico debe coincidir entre `slide_N.png` y `script_N.txt`.

### 2. Ejecutar el generador

```bash
cd ~/Documentos/proyecto_videos
source env/bin/activate
python generador.py
```

El script detecta automáticamente cuántos pares de archivos existen y los procesa en lote.

### 3. Resultado

Los vídeos se exportan en `salida/youtube_video_N.mp4` listos para subir a YouTube.

---

## Formato de Salida

| Propiedad       | Valor              |
|-----------------|--------------------|
| Resolución      | 1920x1080 (16:9)  |
| Códec video     | H.264 (libx264)   |
| Códec audio     | AAC                |
| Pixel format    | yuv420p            |
| FPS             | 30                 |
| Faststart       | Sí (moov al inicio)|
| Voz IA          | am_adam (inglés)   |

---

## Solución de Problemas

### El vídeo se genera pero no se reproduce

Verifica que el átomo `moov` esté al inicio del archivo:

```bash
ffprobe -v trace -i salida/youtube_video_1.mp4 2>&1 | grep "type:'moov'"
# Debe mostrar posición baja (cerca de 40), no al final del archivo
```

Si está al final, asegúrate de que `generador.py` tenga `-movflags +faststart` en `ffmpeg_params`.

### Error "Fuente de tipografía no encontrada"

Instala las fuentes Liberation:

```bash
sudo apt install -y fonts-liberation
```

### Error de memoria GPU

El modelo Kokoro ONNX usa la CPU. Si hay problemas de memoria RAM, cierra otros procesos antes de ejecutar.

### Los subtítulos no aparecen

Verifica que las imágenes PNG en `diapositivas/` tengan exactamente 1920x1080 píxeles.

---

## Licencia

Proyecto de uso interno.
