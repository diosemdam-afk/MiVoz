# Iteración 2 del issue #1 · 2026-12-10

## Qué está verificado
- [CI de 0.13](https://github.com/diosemdam-afk/MiVoz/actions/runs/48603152131): entrega, compilación y paso de pruebas existentes exitosos. No equivale a validar la cámara o los clicks falsos en Android.
- 0.12 usa mediana de hasta cinco, confirmación de saltos, límite de velocidad y área muerta. El tablero chequea que el punto actual y el mostrado coincidan en la tarjeta, la señal sea válida, la postura esté en rango y el panel esté cerrado; la fijación pausa las pérdidas cortas y no debe contar muestras inválidas. 0.13 agrega un avatar virtual, no modifica esa ruta.
- EyeLab entrena sobre 9 objetivos y elige por validación cruzada. La opción Medir precisión original usa 5 objetivos fijos distintos y predicciones crudas, no mide el cursor mostrado, activaciones ni latencia. El tablero proyecta de coordenadas locales del laboratorio a coordenadas del viewport y de ahí a su propio rectángulo. Esa transferencia se cubre con pruebas sintéticas; falta cuantificar error por geometría y postura en el Motorola.
- El proyecto Android se regeneró desde el ZIP, aplicando 0.2–0.13 y el parche de laboratorio; 10 suites existentes, la suite nueva y la verificación de sintaxis JS pasaron localmente. No equivale a una prueba con cámara.
- Este PR no reemplaza el filtro de producción. La entrada opcional de filtro se usa únicamente en pruebas; se comprueba paridad del camino por defecto con 0.13 en 3.900 fotogramas de tres perfiles. No modificar main, número de versión, firma ni Releases.

## Simulación reproducible

```sh
node --test research/device_gaze_benchmark.test.cjs
node research/gaze_benchmark.cjs
node research/gaze_benchmark_v2.cjs
```

Escenarios de 10 objetivos aleatorios por semilla, 4 semillas de desarrollo, 8 del piloto y 8 de validación posterior, en área simulada de 400 × 700 px CSS. Incluye ruido correlacionado, parpadeos, FPS variable, deriva, seguimiento y dos duraciones de error sostenido. Los candidatos comparados usan los mismos datos y la protección de Equilibrado; Kalman de velocidad constante y One Euro no reciben etiquetas. La métrica P90 mide distancia al objetivo; la dispersión RMS mide fluctuación respecto del centro durante la fijación. En los casos fijos excluye los primeros 1250 ms del error, y de los tiempos sólo informa percentiles de los objetivos que se alcanzaron. La tasa de aciertos debe leerse junto a ellos. Los ensayos de seguimiento no requieren activación en el teléfono.

| Validación simulada | P90 limpio (px) | P90 con ráfaga de 200 ms (px) | Desplazamiento P90 en ráfaga (px) | Entrada P90 con ráfaga (ms) | P90 seguimiento (px) |
|---|---:|---:|---:|---:|---:|
| Confort 0.13 | 7,9 | 21,7 | 32,2 | 792 | 122,6 |
| Equilibrado 0.13 | 4,3 | 37,8 | 73,9 | 528 | 43,4 |
| Rápido 0.13 | 2,8 | 67,1 | 136,2 | 363 | 23,0 |
| Equilibrado, confirmación 230 ms | 4,2 | 8,5 | 0,0 | 660 | 123,0 |
| One Euro 1,5/12 | 4,4 | 32,8 | 74,0 | 495 | 38,3 |
| Kalman 0,12 | 3,5 | 50,0 | 73,9 | 495 | 36,4 |

Los 8 candidatos acertaron 80/80 en el escenario de ráfagas cortas sin activaciones erróneas en el tablero simulado. Con ráfagas de ~1,55 s que parecen una mirada válida, **todos** pueden activar una zona incorrecta: 40–67 activaciones simuladas sobre 80 ensayos por candidato. Son eventos de un tablero virtual con fijación de 650 ms, no emisiones de voz reales, y no se trasladan directamente al ajuste del tablero. Los saltos periódicos se inyectaron después del estimador: no son un modelo de error de MediaPipe. Demorar la confirmación reduce los saltos breves a cambio de 132 ms en el P90 de entrada y peor seguimiento; no recomendar como nuevo valor por defecto. One Euro 1,5/12 es un candidato para pruebas en movimiento, no una solución al error sostenido. Primero separar error de cámara/calibración de error de filtro y evaluar el veto de pose y baja confianza antes de suavizar.

## Comparación breve en Motorola Edge 70 (adulto voluntario)
1. Desde el artefacto privado de Actions, instalar **Mi Voz Laboratorio**, aplicación separada con ID distinto. No desinstalar Mi Voz. No es una actualización ni usa firma/secretos de producción.
2. Teléfono apoyado de frente, luz pareja sin contraluz. En Eye Lab, calibrar 9 puntos. Elegir perfil y el tiempo habitual de fijación. Entrar en **Medir cursor**; la prueba es muda y no activa el tablero.
3. Completar Mirada (unos 30 s) y Táctil con los mismos objetivos. Mouse USB/Bluetooth si hay uno. Son 6 objetivos de fijación y 2 móviles; en fijo mirar o tocar/hacer clic, en móvil arrastrar con el dedo o seguir con el mouse sin volver a pulsar. Mantener geometría y distancia. Repetir con una serie nueva y orden invertido para reducir aprendizaje. Si aparece fatiga, detener.
4. **Ver métricas JSON** muestra sólo métricas agregadas locales para copiar si el adulto quiere. No guarda ni envía imágenes, video, rasgos faciales, identidad ni series de coordenadas. El P90 se mide en píxeles CSS del campo; no informar mm hasta medir la zona física. Tacto y mouse activan por toque/clic, mirada por fijación: comparar entrada y activación por separado, y errores de objetivo por cada modalidad; no llamar a esto latencia de sensor. Los vecinos son celdas simuladas, no el tablero de comunicación. Una sesión no prueba equivalencia con mouse ni adecuación clínica.

## Fuentes y decisión
- [One Euro, Casiez et al.](https://doi.org/10.1145/2207676.2208639): corte adaptativo para reducir temblor sin tanto retardo en movimiento.
- [GazeCapture/iTracker, Krafka et al.](https://gazecapture.csail.mit.edu/): alternativa por apariencia entrenada en móviles; otra cámara e inferencia, no reemplazo comprobado para Android.
- [MPIIGaze, Zhang et al.](https://pubmed.ncbi.nlm.nih.gov/29990057/): evidencia sobre resolución, iluminación y ambos ojos en webcams; no usar sus resultados como referencia directa del teléfono.
- [MGazeNet, Zhu et al.](https://onlinelibrary.wiley.com/doi/full/10.1155/2024/2644725) y [estudio de seguimiento con smartphone, Valliappan et al.](https://www.nature.com/articles/s41467-020-18360-5): probar primero luz pareja, distancia fija y rango de pose. Evaluar medición de exposición/ritmo de cámara, muestras perdidas y estabilidad binocular antes de cambiar modelo, pedir permisos nuevos o incorporar datos reales. No entrenar con imágenes de usuarios en este PR.

### Corrección del instrumento (JSON esquema 2)
- Cada modo tiene sus propias instrucciones en el seguimiento: arrastrar con el dedo en Táctil, mover sin clic en Mouse y seguir con la mirada en Mirada. El movimiento táctil sólo se mide durante el contacto de un dedo; ni el contacto ni el arrastre cuentan como activaciones en esas dos pruebas móviles.
- Para distinguir suavizado de exclusión de muestras, comparar `rawPairedP90CssPx` y `shownPairedP90CssPx` **en los mismos fotogramas**. Leerlos junto a `scoredFrames`, `rawScoredFrames`, `pairedScoredFrames` y las coberturas `pairedCoveragePct` (de los fotogramas puntuados) y `pairedCoverageOfRawPct` (de los puntos crudos válidos). La pérdida de señal y los huecos temporales se informan aparte. Los antiguos P90 crudo y mostrado pueden usar conjuntos distintos.
- Los seis objetivos fijos de un informe esquema 1 siguen siendo útiles: no hace falta repetirlos sólo por esta corrección. Para la comparación táctil en movimiento, usar esquema 2. La corrección no cambia ni el filtro ni el tablero de producción.
