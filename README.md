# Mi Voz · Una mirada, una voz

Proyecto de comunicación aumentativa y alternativa mediante seguimiento ocular, creado y desarrollado por Emiliano Dioses en Rosario, Argentina. Está destinado a niños y niñas que necesitan otras formas de comunicarse, independientemente de su diagnóstico. Mi objetivo es que la posibilidad de comunicarse no dependa del poder adquisitivo de una familia.

**Android 0.20** — compilación completada correctamente. El funcionamiento con personas usuarias reales y la precisión del seguimiento ocular aún requieren evaluación supervisada. No es un producto sanitario validado ni un sustituto de la comunicación asistida existente.

## Conocer el proyecto

- [Landing (HTML autónomo)](docs/index.html): explicación, ilustraciones, demo sin cámara y convocatoria.
- [Versiones compiladas](https://github.com/diosemdam-afk/MiVoz/releases/latest).
- [Compilación de la 0.20](https://github.com/diosemdam-afk/MiVoz/actions/runs/49004241646).
- [Colaboración en componentes y hardware](https://github.com/diosemdam-afk/MiVoz/issues/4).
- [Cómo colaborar](CONTRIBUTING.md).

## Software actual

Android, WebView, JavaScript, MediaPipe y voz local. El tablero principal permite calibrar recortes oculares de ambos ojos y coordenadas del iris, comparar referencias de dos o cuatro tarjetas y seleccionar por coincidencia continua de 1,5 segundos con retorno a PAUSA. El cursor queda en el laboratorio de investigación. Hay 76 mensajes locales. El nuevo motor debe probarse con cámara real y condiciones individuales.

## Próximos objetivos

Validación del reconocimiento ocular, reducción de selecciones accidentales, investigación de cámaras externas, montura con microcámaras NIR, compensación de movimiento de cabeza, y adaptación a iOS. La fase de hardware es conceptual: no existe aún un prototipo terminado.

## Compilación

El flujo actual de GitHub Actions extrae el proyecto Android base y aplica los parches versionados. La firma de distribución se guarda en un secreto de GitHub Actions; nunca debe copiarse al repositorio. No se requiere ese secreto para participar en investigación y pruebas locales sin firma de distribución.

## Apertura del proyecto

El objetivo es colaborar públicamente. El repositorio sigue privado mientras se revisa su historial, los permisos, las dependencias y una licencia explícita para el código propio. No se presume licencia sobre recursos de terceros. La publicación requiere completar esa revisión y que el propietario habilite la visibilidad pública.

No subir imágenes o datos identificables de menores, archivos de calibración, credenciales ni claves de firma.
