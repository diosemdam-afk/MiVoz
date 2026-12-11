# Mi Voz 0.18 · Conversation gateway

El APK puede utilizarse sin este servidor para sus 76 tarjetas locales. La nueva conversación requiere un servicio HTTPS autenticado. No está desplegado ni configurado por este commit.

## Despliegue por el administrador
1. En un servidor controlado por el administrador, copiar esta carpeta. Crear `.env` a partir de `.env.example`, limitar sus permisos (chmod 600), generar un token aleatorio con `openssl rand -hex 32` y configurar las claves de OpenAI y ElevenLabs y un voice ID autorizado apropiado para la usuaria. No enviar secretos por chat ni subirlos a GitHub. Las API tienen facturación separada.
2. Ejecutar `docker compose up -d --build`. El contenedor escucha únicamente en el puerto 8188 del loopback del host. Publicar un subdominio HTTPS mediante proxy inverso a http://127.0.0.1:8188, con certificado válido, límite de cuerpo de 4 KB, límite de solicitudes y tiempos de espera adecuados. No exponer el puerto 8188 directamente ni aceptar HTTP sin TLS.
3. Comprobar /health. La ruta solo verifica disponibilidad del servidor, no las cuentas externas.
4. En Mi Voz: Conversar, indicar URL base HTTPS sin ruta y token de acceso. Elegir tablero de cuatro opciones, verificar calibración y probar con un adulto. Dictar opcionalmente mediante Android o escribir la pregunta. Revisar y pulsar Generar opciones. El dictado puede apagar la cámara al cambiar de actividad; volver a activarla y recuperar calibración si corresponde. Pulsar Mirada, elegir respuesta, mirar PAUSA y confirmar Decir. Si se cancela, no se transmite la respuesta a ElevenLabs.

## Privacidad y límites
Solo preguntas revisadas van a OpenAI; solo texto confirmado a ElevenLabs. No se envían imágenes del seguimiento ocular. El reconocimiento del sistema Android puede transmitir audio según el proveedor. No se guardan conversaciones en el gateway ni se registran cuerpos en logs propios; revisar configuración de logs del proxy y políticas de retención de proveedores. store=false no equivale a ausencia garantizada de retención por el proveedor. Para menores, no enviar información identificable ni sanitaria; el adulto responsable debe evaluar consentimiento, condiciones de uso y protección de datos antes de habilitar servicios. No usar en emergencias ni interpretar sugerencias como mensajes sin confirmación. El servidor limita solicitudes globalmente; para una instalación pública hacen falta identidad individual, cuotas, controles de abuso y revisión de seguridad adicionales.

Pruebas: `python -m unittest discover -s conversation_server`. Las pruebas usan respuestas simuladas; no verifican facturación, claves, audio real, reconocimiento de voz ni funcionamiento ocular en Android.

Referencias:
- https://platform.openai.com/docs/api-reference/responses/create
- https://elevenlabs.io/docs/api-reference/text-to-speech/convert
- https://developer.android.com/reference/android/speech/RecognizerIntent
