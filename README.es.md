# Voz que Escucha

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

[![Voz que Escucha](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/)

## Qué es

[Construir desde cero (playbook)](PLAYBOOK.md) · [Medición local](medicao.json)

Puedes interrumpir la respuesta a mitad de una frase y hacer una corrección. El prototipo escucha durante la reproducción, termina la tarea anterior y espera a que hagas una pausa para responder. Este modo es semidúplex. Los turnos de habla se alternan y el micrófono permanece activo. Cada turno empieza desde cero y el eco se limita a repetir la transcripción.

Aquí encontrarás el kit de Python y el playbook. El itinerario de aprendizaje está en la [guía PT/EN/ES](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/).

## El proceso, de principio a fin

Desde la raíz del kit, usa Linux, Python 3.11 o superior y NumPy. El banco de pruebas predeterminado funciona sin tarjeta de sonido, claves, GPU ni modelos.

1. 🧠 Comprueba el entorno con `python3 -c "import numpy; print(numpy.__version__)"`. La dependencia figura en [requirements.txt](requirements.txt).
2. 🧠 Compara las opciones con `python3 voz.py escolher`. Los enlaces abren la documentación oficial. Comprueba el acceso a Gemini Live y las ventajas del plan en tu cuenta. La [ayuda de Google](https://support.google.com/gemini/answer/15274899) describe Live en la aplicación móvil y permite consultar los requisitos. Los [planes de Google AI](https://one.google.com/about/google-ai-plans/) detallan las ventajas de cada plan. La cuenta del usuario no se consultó.
3. ⚙️ Ejecuta `python3 -m unittest -v`. Las pruebas sustituyen también el micrófono, el agente y los motores locales.
4. ⚙️ Ejecuta `python3 voz.py bancada`. El programa inyecta un WAV sintético e imprime el informe en JSON. Para usar tu grabación, añade `--wav entrada.wav`. Usa audio PCM de hasta 90 segundos. Los formatos PCM distintos de mono, 16 bits y 16 kHz requieren FFmpeg.
5. 🧠 Consulta `python3 voz.py bancada --help` y `python3 voz.py live --help`. Para usar voz real, consulta las condiciones y los comandos en el [playbook](PLAYBOOK.md#voz-real-opcional).
6. 🤖 Con `--agente claude`, el programa envía la transcripción al `claude -p` de la suscripción. Úsalo solo si has iniciado sesión con una suscripción y tienes autorización para compartir el texto. La opción predeterminada `--agente eco` mantiene el turno en el equipo local.

## Qué mide el reloj

El 20/12/2026, en este equipo, [una ejecución con un tono y una respuesta simulada](medicao.json) produjo los tiempos de la tabla. El reloj monotónico mide los intervalos entre procesos. Cada trama dura 20 ms.

| Campo | Inicio y fin | ms |
|---|---|---:|
| deteccao_ms | Desde la recepción de la primera trama por encima del umbral hasta la confirmación de tres consecutivas | 40,238 |
| cancelamento_ms | Desde la confirmación hasta completar la espera de la salida del proceso y su limpieza | 6,919 |
| corte_ms | Desde la primera trama por encima del umbral hasta que termina la cancelación | 47,156 |
| fechamento_ms | Desde la última trama por encima del umbral hasta que se da por terminada el habla | 400,607 |
| texto_pronto_ms | Desde el fin del habla hasta que se obtiene el texto simulado | 0,393 |
| apos_fechamento_ms | Desde el fin del habla hasta que el reproductor lee el primer bloque de la respuesta | 125,269 |
| resposta_ms | Desde la última trama por encima del umbral hasta esa primera lectura | 525,875 |

El banco de pruebas espera a que el proceso en segundo plano empiece a consumir audio. Inyecta el WAV al ritmo de las tramas y añade silencio al final. Mide el primer turno. El tiempo de respuesta incluye el arranque del reproductor. En modo real, también incluye la espera en cola cuando está configurada, la transcripción y la síntesis del primer fragmento.

No había tarjeta de captura. La prueba no mide el recorrido entre la boca, el micrófono, los búferes y el altavoz. Para medirlo, graba con un equipo externo la interrupción y la salida en la misma línea de tiempo. En una segunda ronda, con una grabación inyectada y Whisper + Chatterbox de inemavox, el banco de pruebas midió **41,799 ms** hasta el cierre del proceso de reproducción y **40,029 s** entre la última trama por encima del umbral y el primer bloque de la respuesta. Los procesos arrancaron en frío y la prueba incluyó el paso por la cola de la GPU. El agente utilizado fue el eco.

## Uso responsable

Usa auriculares. El detector mide la energía de la señal y puede confundir el sonido del propio altavoz o de un teclado con el habla. La voz de Nei ya funciona de forma local en inemavox. Este kit usa la voz predeterminada, sin muestra de referencia. Usa la voz de terceros solo con su consentimiento explícito para la finalidad y la difusión previstas. Evita grabar conversaciones ajenas.

## Proyectos relacionados

- [gptlive12](https://github.com/linnoff88-dev/gptlive12) examina la voz y la cámara en un mismo producto.
- [claude-gemini](https://github.com/linnoff88-dev/claude-gemini) explora ocho maneras de combinar los dos asistentes.
- [inemavox](https://github.com/linnoff88-dev/inemavox) proporciona los motores locales de transcripción y síntesis.
- [robo-conversa](https://github.com/linnoff88-dev/robo-conversa) lleva la conversación a un robot de sobremesa con pantalla.
- [teste-voz-sozinho](https://github.com/linnoff88-dev/teste-voz-sozinho) verifica diálogos completos y comprueba la memoria con archivos de audio.

## Prueba con Fish Audio

ARCKHÉ AI realizó la prueba el 20/12/2026. Una llamada TTS con el modelo gratuito y la voz preconfigurada Clara devolvió 5,34 s de audio PCM en portugués. El primer bloque llegó en 1.249,1 ms. La prueba Duplex reprodujo la misma grabación mediante WebSocket y envió una respuesta de texto fija. En la prueba con interrupción, el primer audio de la respuesta llegó 400,8 ms después de enviar ese texto. Volvimos a enviar la grabación mientras se transmitía la respuesta. La API emitió `reply.interrupted`. Estas mediciones parten de momentos distintos.

- Sin clave, ejecuta `python3 voz.py bancada`.
- Con autorización para realizar la prueba y `FISH_AUDIO_API_KEY` en el entorno, ejecuta `python3 fish_test.py tts --saida teste-fish.wav`.
- Para repetir la prueba Duplex, instala `msgpack>=1,<2` y `websockets>=15,<17` en tu entorno de Python y ejecuta `python3 fish_test.py duplex --entrada teste-fish.wav --saida resposta-fish.wav`. La entrada se envía en PCM mono a 24 kHz y se repite una vez para intentar interrumpir la respuesta. La respuesta usa la frase fija, sin recurrir a un servicio externo para tomar decisiones. Consulta la [API](https://docs.fish.audio/api-reference/endpoint/websocket/duplex-api-converse).