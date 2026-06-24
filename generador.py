import os
import re
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, AudioFileClip, CompositeVideoClip

# --- CONFIGURACIÓN DE RUTAS ---
DIAPOSITIVAS_DIR = "diapositivas"
SCRIPTS_DIR = "scripts"
OUTPUT_DIR = "salida"

# Buscar fuente nativa de Ubuntu para el renderizado nativo en Python
FUENTE_SISTEMA = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
if not os.path.exists(FUENTE_SISTEMA):
    FUENTE_SISTEMA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# --- ASIGNACIÓN LOCAL DEL MOTOR DE VOZ IA ---
MODELO_ONNX = "kokoro-v1.0.onnx"
VOCES_BIN = "voices-v1.0.bin"

if not os.path.exists(MODELO_ONNX) or not os.path.exists(VOCES_BIN):
    raise FileNotFoundError(
        "❌ Faltan los archivos del modelo en la carpeta. "
        "Asegúrate de tener 'kokoro-v1.0.onnx' y 'voices-v1.0.bin' en el mismo directorio."
    )

print("🧠 Cargando modelo de Inteligencia Artificial local...")
kokoro = Kokoro(MODELO_ONNX, VOCES_BIN)
VOZ_INGLES = "am_adam"  # Voz masculina premium de YouTube. Femenina: "af_heart"


def dividir_texto_en_frases(texto):
    """Fragmenta el guion en oraciones utilizando signos de puntuación."""
    frases = re.split(r'(?<=[.?!,])\s+', texto)
    return [f.strip() for f in frases if f.strip()]


def dibujar_subtitulo_en_imagen(ruta_slide, texto_frase, ruta_fuente):
    """Genera una imagen con el texto del subtítulo incrustado en memoria sin usar archivos temporales."""
    img = Image.open(ruta_slide).convert("RGBA")
    ancho, alto = img.size

    capa_texto = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(capa_texto)

    font = ImageFont.truetype(ruta_fuente, 38)

    # Ancho máximo permitido para el texto (80% del ancho del video)
    max_txt_ancho = int(ancho * 0.80)

    # Wrap manual: partir el texto en líneas que quepan en max_txt_ancho
    palabras = texto_frase.split()
    lineas = []
    linea_actual = ""
    for palabra in palabras:
        prueba = f"{linea_actual} {palabra}".strip()
        bbox_prueba = draw.textbbox((0, 0), prueba, font=font)
        if (bbox_prueba[2] - bbox_prueba[0]) > max_txt_ancho and linea_actual:
            lineas.append(linea_actual)
            linea_actual = palabra
        else:
            linea_actual = prueba
    if linea_actual:
        lineas.append(linea_actual)

    # Calcular tamaño total del bloque de texto
    line_height = font.getmetrics()[1] + 8
    txt_alto_total = line_height * len(lineas)
    txt_ancho_total = max(draw.textbbox((0, 0), l, font=font)[2] - draw.textbbox((0, 0), l, font=font)[0] for l in lineas)

    # Coordenadas de la caja con padding generoso
    pad_x, pad_y = 80, 25
    box_w = txt_ancho_total + pad_x * 2
    box_h = txt_alto_total + pad_y * 2
    x0 = (ancho - box_w) // 2
    y0 = alto - 130 - box_h // 2
    x1 = x0 + box_w
    y1 = y0 + box_h

    # Clamping: nunca salirse de los bordes de pantalla
    margen = 30
    if x0 < margen:
        x0 = margen
        x1 = x0 + box_w
    if x1 > ancho - margen:
        x1 = ancho - margen
        x0 = x1 - box_w
    if y0 < margen:
        y0 = margen
    if y1 > alto - margen:
        y1 = alto - margen

    # Dibujar fondo negro semitransparente
    draw.rectangle([x0, y0, x1, y1], fill=(0, 0, 0, 180))

    # Dibujar cada línea centrada dentro de la caja
    y_texto = y0 + pad_y
    for linea in lineas:
        bbox_lin = draw.textbbox((0, 0), linea, font=font)
        lin_ancho = bbox_lin[2] - bbox_lin[0]
        x_texto = x0 + (box_w - lin_ancho) // 2
        draw.text((x_texto, y_texto), linea, font=font, fill=(255, 255, 255, 255))
        y_texto += line_height

    img_final = Image.alpha_composite(img, capa_texto).convert("RGB")
    return np.array(img_final)


def procesar_video_youtube(num_id):
    print(f"\n🎬 Produciendo Vídeo #{num_id}...")
    
    slide_path = os.path.join(DIAPOSITIVAS_DIR, f"slide_{num_id}.png")
    script_path = os.path.join(SCRIPTS_DIR, f"script_{num_id}.txt")
    output_video_path = os.path.join(OUTPUT_DIR, f"youtube_video_{num_id}.mp4")
    audio_temp = f"temp_audio_{num_id}.wav"
    
    if not os.path.exists(slide_path) or not os.path.exists(script_path):
        print(f"⚠️ Saltando ID {num_id}: No se encuentra 'slide_{num_id}.png' o 'script_{num_id}.txt'")
        return

    with open(script_path, "r", encoding="utf-8") as f:
        texto_completo = f.read().strip()

    # 1. Crear el audio de la presentación usando Kokoro-TTS
    print("🎙️ Generando síntesis de voz en inglés...")
    samples, sample_rate = kokoro.create(texto_completo, voice=VOZ_INGLES, speed=1.0, lang="en-us")
    sf.write(audio_temp, samples, sample_rate)
    
    audio_clip = AudioFileClip(audio_temp)
    duracion_total = audio_clip.duration
    
    # 2. Segmentar el guion y generar las diapositivas con sus respectivos textos
    frases = dividir_texto_en_frases(texto_completo)
    video_frases_clips = []
    
    palabras_totales = len(texto_completo.split())
    tiempo_por_palabra = duracion_total / max(palabras_totales, 1)
    
    tiempo_acumulado = 0.0
    for frase in frases:
        num_palabras = len(frase.split())
        duracion_frase = num_palabras * tiempo_por_palabra
        
        # Generar fotograma compuesto nativamente en Python usando PIL
        fotograma_con_texto = dibujar_subtitulo_en_imagen(slide_path, frase, FUENTE_SISTEMA)
        
        # Crear clips de vídeo basados en la imagen en memoria
        clip_frase = ImageClip(fotograma_con_texto).set_duration(duracion_frase).set_start(tiempo_acumulado)
        video_frases_clips.append(clip_frase)
        
        tiempo_acumulado += duracion_frase

    # 3. Composición maestra del vídeo concatenado
    video_final = CompositeVideoClip(video_frases_clips).set_audio(audio_clip).set_duration(duracion_total)
    
    # 4. EXPORTACIÓN COMPATIBLE MOVIEPY 1.0.3 (YUV420p corregido)
    print("🚀 Compilando MP4 compatible...")
    video_final.write_videofile(
        output_video_path,
        fps=30,
        codec="libx264",
        audio_codec="aac",
        ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        logger=None
    )
    
    # Limpieza estricta de archivos temporales
    audio_clip.close()
    if os.path.exists(audio_temp):
        os.remove(audio_temp)
    print(f"✅ ¡Vídeo exportado con éxito!: {output_video_path}")


def detectar_cantidad_videos():
    """Detecta automáticamente el número de pares slide_N.png + script_N.txt disponibles."""
    max_id = 0
    for archivo in os.listdir(DIAPOSITIVAS_DIR):
        match = re.match(r'slide_(\d+)\.png', archivo)
        if match:
            num = int(match.group(1))
            script_path = os.path.join(SCRIPTS_DIR, f"script_{num}.txt")
            if os.path.exists(script_path):
                max_id = max(max_id, num)
    return max_id


if __name__ == "__main__":
    os.makedirs(DIAPOSITIVAS_DIR, exist_ok=True)
    os.makedirs(SCRIPTS_DIR, exist_ok=True)
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    CANTIDAD_DE_VIDEOS = detectar_cantidad_videos()
    print(f"📂 Detectados {CANTIDAD_DE_VIDEOS} pares de diapositivas/scripts para procesar.")

    if CANTIDAD_DE_VIDEOS == 0:
        print("⚠️ No se encontraron pares slide_N.png + script_N.txt en las carpetas.")
    else:
        for i in range(1, CANTIDAD_DE_VIDEOS + 1):
            try:
                procesar_video_youtube(i)
            except Exception as e:
                print(f"❌ Error crítico procesando el índice #{i}: {e}")

    print("\n🎉 ¡Automatización completada!")
