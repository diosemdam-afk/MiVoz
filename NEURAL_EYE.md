# Mi Voz 0.17 — Investigación ocular

## Motores
- Clásico: MediaPipe y calibración anterior, perfil original conservado.
- Óptico experimental: contraste y centro oscuro de recortes de ambos ojos, corrección acotada de landmarks, comparación de regresión y red RBF local (centros de calibración; pesos de salida regularizados). Se conserva la regresión si no hay mejora de al menos 10% en validación por objetivo excluido. No es MGazeNet ni MobileGaze preentrenado.
- MobileGaze ONNX: runtime local WASM e importación explícita mediante selector Android. Contrato upstream Gaze360: tensor float32 RGB 1×3×448×448, ImageNet normalization, salidas `yaw` y `pitch` de 90 logits, intervalos de 4 grados. Solo cursor experimental, sin voz ocular, sin parpadeo de página. No se incluyen pesos; obtener autorización conforme a las licencias antes de importar. No se ha probado un modelo real en el teléfono. MGazeNet no integrado: requiere revisar licencia, pesos y contrato de entradas específico.

## Prueba supervisada con adulto
Actualizar sin desinstalar. En Ajustes elegir Clásico u Óptico y cerrar ajustes. Activar cámara y calibrar nueve puntos; cada motor conserva su perfil independiente. Comparar desplazamientos pequeños, fijación y latencia en condiciones de luz y postura iguales. No usar voz ocular hasta verificar el cursor. Para MobileGaze, importar archivo ONNX compatible autorizado en Ajustes; volver a activar cámara y calibrar. El archivo queda en memoria, debe volver a importarse después de cerrar el proceso. El hash separa calibraciones de distintos archivos. No se guardan imágenes de cámara ni se envían a Internet. No asumir equivalencia con mouse ni eficacia clínica.

## Referencias
- https://github.com/yakhyo/gaze-estimation/blob/main/onnx_inference.py
- https://github.com/yakhyo/gaze-estimation/blob/main/onnx_export.py
- https://github.com/erkil1452/gaze360/blob/master/LICENSE.md
- https://github.com/GanchengZhu/PhoneRealTimeGazeEstimation
- https://github.com/GanchengZhu/GazeFollower
- https://onnxruntime.ai/docs/tutorials/web/deploy.html

Los tests sintéticos comprueban centro óptico, contraste, persistencia y decodificación angular; no demuestran precisión clínica ni compatibilidad con un archivo externo real.
