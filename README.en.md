# A Voice That Listens

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

[![A Voice That Listens](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/)

## What it is

[Build from scratch (playbook)](PLAYBOOK.md) · [Local measurements](medicao.json)

You can interrupt a response mid-sentence and make a correction. The prototype listens during playback, stops the previous task, and waits for you to pause before responding. This is half-duplex mode. The speakers take turns, and the microphone stays active. Each turn starts from scratch, and the echo agent simply repeats the transcript.

The Python kit and playbook are here. The learning path is in the [PT/EN/ES guide](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/).

## The process from start to finish

From the kit’s root directory, use Linux, Python 3.11 or later, and NumPy. The default benchmark runs without a sound card, API keys, a GPU, or models.

1. 🧠 Check your environment with `python3 -c "import numpy; print(numpy.__version__)"`. The dependency is listed in [requirements.txt](requirements.txt).
2. 🧠 Compare the options with `python3 voz.py escolher`. The links open the official documentation. Check Gemini Live access and plan benefits in your account. Google’s help page describes Live in the mobile app and lists the requirements. The Google AI plans page details the benefits of each plan. We did not check the user’s account. [Google Help](https://support.google.com/gemini/answer/15274899) · [Google AI plans](https://one.google.com/about/google-ai-plans/)
3. ⚙️ Run `python3 -m unittest -v`. The tests substitute the microphone, the agent, and the local engines.
4. ⚙️ Run `python3 voz.py bancada`. The program injects a synthetic WAV and prints a JSON report. To use your own recording, pass `--wav entrada.wav`. Use PCM audio up to 90 seconds long. PCM formats other than 16-bit, 16 kHz mono require FFmpeg.
5. 🧠 Check `python3 voz.py bancada --help` and `python3 voz.py live --help`. For live voice, see the requirements and commands in the [playbook](PLAYBOOK.md#voz-real-opcional).
6. 🤖 With `--agente claude`, the program sends the transcript to `claude -p` through your subscription. Use this option only when signed in through your subscription and authorized to share the text. The default, `--agente eco`, keeps the turn local.

## What the clock measures

On December 20, 2026, [a run with a tone and a simulated response](medicao.json) on this machine produced the timings below. The monotonic clock measures intervals across processes. Each frame is 20 ms long.

| Field | Start and end | ms |
|---|---|---:|
| deteccao_ms | From receiving the first loud frame to confirming three in a row | 40.238 |
| cancelamento_ms | From confirmation through waiting for the process to exit and cleaning it up | 6.919 |
| corte_ms | From the first loud frame to completion of cancellation | 47.156 |
| fechamento_ms | From the last loud frame to detection of the end of speech | 400.607 |
| texto_pronto_ms | From detection of the end of speech to receipt of the simulated text | 0.393 |
| apos_fechamento_ms | From detection of the end of speech until the player reads the first response block | 125.269 |
| resposta_ms | From the last loud frame to that first read | 525.875 |

The benchmark waits for the background process to start consuming audio. It injects the WAV at the frame rate and adds silence at the end. It measures the first turn. Response time includes player startup. In live mode, it also includes queue time when configured, transcription, and synthesis of the first segment.

The capture card was unavailable. The test does not measure the path from the mouth through the microphone and buffers to the speaker. To measure that path, record the interruption and the output externally on the same timeline. In a second run with an injected recording and inemavox’s Whisper + Chatterbox, the benchmark measured **41.799 ms** until the playback process shut down and **40.029 s** from the last loud frame to the first response block. The test used cold-started processes and included time in the GPU queue. It used the echo agent.

## Responsible use

Use headphones. The detector measures audio energy and can mistake sound from its own speaker or from a keyboard for speech. Nei’s voice already runs locally in inemavox. This kit uses the default voice without a reference sample. Use someone else’s voice only with their explicit consent for the intended purpose and distribution. Avoid recording other people’s conversations.

## Related projects

- [gptlive12](https://github.com/linnoff88-dev/gptlive12) examines voice and camera features in the same product.
- [claude-gemini](https://github.com/linnoff88-dev/claude-gemini) explores eight ways to combine the two assistants.
- [inemavox](https://github.com/linnoff88-dev/inemavox) provides the local transcription and synthesis engines.
- [robo-conversa](https://github.com/linnoff88-dev/robo-conversa) brings conversation to a desktop robot with a screen.
- [teste-voz-sozinho](https://github.com/linnoff88-dev/teste-voz-sozinho) tests complete conversations and memory using audio files.

## Fish Audio test

ARCKHÉ AI ran this test on December 20, 2026. A TTS call using the free model and the preset Clara voice returned 5.34 s of Portuguese PCM audio. The first block arrived in 1,249.1 ms. The Duplex test played back the same recording over WebSocket and sent a fixed text response. In the interruption test, the first response audio arrived 400.8 ms after we sent that text. We sent the recording again while the response was streaming. The API emitted `reply.interrupted`. These timings have different starting points.

- Without a key, run `python3 voz.py bancada`.
- With authorization to run the test and `FISH_AUDIO_API_KEY` set in the environment, run `python3 fish_test.py tts --saida teste-fish.wav`.
- To repeat the Duplex test, install `msgpack>=1,<2` and `websockets>=15,<17` in your Python environment and run `python3 fish_test.py duplex --entrada teste-fish.wav --saida resposta-fish.wav`. The test sends the input as 24 kHz mono PCM and repeats it once to attempt an interruption. The response uses the fixed phrase without relying on an external service to decide what to say. [API documentation](https://docs.fish.audio/api-reference/endpoint/websocket/duplex-api-converse)