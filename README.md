# Voz que Escuta

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

[![Voz que Escuta](capa/capa.png)](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/)

## O que é

[Construir do zero (playbook)](PLAYBOOK.md) · [Medição local](medicao.json)

Você pode interromper a resposta no meio da frase e fazer uma correção. O protótipo escuta durante a reprodução, encerra a tarefa anterior e espera sua pausa para responder. Esse modo é meio-duplex. Os turnos de fala se alternam e o microfone permanece ativo. Cada turno começa do zero e o eco apenas repete a transcrição.

O kit Python e o playbook estão aqui. A trilha de aprendizado está no [guia PT/EN/ES](https://linnoff88-dev.github.io/arckhe-voz-que-escuta/guia/).

## O processo, do início ao fim

Na raiz do kit, use Linux, Python 3.11 ou superior e NumPy. A bancada padrão dispensa placa de som, chaves, GPU e modelos.

1. 🧠 Confira o ambiente com `python3 -c "import numpy; print(numpy.__version__)"`. A dependência está em [requirements.txt](requirements.txt).
2. 🧠 Compare as opções com `python3 voz.py escolher`. Os links abrem a documentação oficial. Confira o acesso ao Gemini Live e os benefícios do plano na sua conta. A [ajuda do Google](https://support.google.com/gemini/answer/15274899) descreve o Live no app móvel e permite conferir requisitos. Os [planos Google AI](https://one.google.com/about/google-ai-plans/) detalham benefícios por plano. A conta do usuário não foi consultada.
3. ⚙️ Rode `python3 -m unittest -v`. Os testes substituem inclusive o microfone, o agente e os motores locais.
4. ⚙️ Execute `python3 voz.py bancada`. O programa injeta um WAV sintético e imprime o relatório JSON. Para usar sua gravação, passe `--wav entrada.wav`. Use PCM de até 90 segundos. Formatos PCM diferentes de mono, 16 bits e 16 kHz exigem FFmpeg.
5. 🧠 Confira `python3 voz.py bancada --help` e `python3 voz.py live --help`. Para voz real, veja as condições e os comandos no [playbook](PLAYBOOK.md#voz-real-opcional).
6. 🤖 Com `--agente claude`, o programa envia a transcrição ao `claude -p` da assinatura. Use apenas com login por assinatura e autorização para compartilhar o texto. O padrão `--agente eco` mantém o turno local.

## O que o relógio mede

Em 20/12/2026, nesta máquina, [uma execução com tom e resposta simulada](medicao.json) produziu os tempos abaixo. O relógio monotônico mede intervalos entre processos. Cada quadro tem 20 ms.

| Campo | Início e fim | ms |
|---|---|---:|
| deteccao_ms | Recepção do primeiro quadro alto até confirmar três seguidos | 40,238 |
| cancelamento_ms | Confirmação até aguardar a saída e limpar o processo | 6,919 |
| corte_ms | Primeiro quadro alto até concluir o cancelamento | 47,156 |
| fechamento_ms | Último quadro alto até fechar a fala | 400,607 |
| texto_pronto_ms | Fechamento até obter o texto simulado | 0,393 |
| apos_fechamento_ms | Fechamento até o player ler o primeiro bloco da resposta | 125,269 |
| resposta_ms | Último quadro alto até essa primeira leitura | 525,875 |

A bancada espera o processo de fundo começar a consumir áudio. Injeta o WAV no ritmo dos quadros e acrescenta silêncio ao fim. Mede o primeiro turno. A resposta inclui a inicialização do player. Em modo real, inclui também a fila, quando configurada, a transcrição e a síntese do primeiro trecho.

A placa de captura estava ausente. O teste não mede o caminho entre boca, microfone, buffers e alto-falante. Para medir isso, grave externamente a interrupção e a saída na mesma linha do tempo. Em uma segunda rodada, com gravação injetada e Whisper + Chatterbox do inemavox, a bancada mediu **41,799 ms** até fechar o processo de reprodução e **40,029 s** entre o último quadro alto e o primeiro bloco da resposta. O teste rodou com processos iniciados a frio e incluiu a passagem pela fila de GPU. O agente foi o eco.

## Uso responsável

Use fones. O detector mede energia e pode confundir o próprio alto-falante ou um teclado com fala. A voz do Nei já roda localmente no inemavox. Este kit usa a voz padrão, sem amostra de referência. Só use a voz de terceiros com consentimento explícito para a finalidade e a divulgação pretendidas. Evite gravar conversas de outras pessoas.

## Projetos vizinhos

- [gptlive12](https://github.com/linnoff88-dev/arckhe-gptlive12) examina voz e câmera no mesmo produto.
- [claude-gemini](https://github.com/linnoff88-dev/arckhe-claude-gemini) explora oito maneiras de combinar os dois assistentes.
- [inemavox](https://github.com/inematds/inemavox) fornece os motores locais de transcrição e síntese.
- [robo-conversa](https://github.com/linnoff88-dev/arckhe-robo-conversa) leva a conversa a um robô de mesa com tela.
- [teste-voz-sozinho](https://github.com/linnoff88-dev/arckhe-teste-voz-sozinho) verifica diálogos completos e memória com arquivos de áudio.

## Ensaio Fish Audio

Testado pelo ARCKHÉ AI em 20/12/2026. Uma chamada TTS com o modelo gratuito e a voz pronta Clara retornou 5,34 s de PCM em português. O primeiro bloco chegou em 1.249,1 ms. O ensaio Duplex reproduziu o mesmo áudio gravado via WebSocket e enviou uma resposta de texto fixa. No ensaio com interrupção, o primeiro áudio da resposta chegou em 400,8 ms após o envio desse texto. Enviamos de novo a gravação enquanto a resposta era transmitida. A API emitiu `reply.interrupted`. Esses relógios têm pontos de partida distintos.

- Sem chave, rode `python3 voz.py bancada`.
- Com autorização de teste e `FISH_AUDIO_API_KEY` no ambiente, rode `python3 fish_test.py tts --saida teste-fish.wav`.
- Para repetir o teste Duplex, instale `msgpack>=1,<2` e `websockets>=15,<17` no seu ambiente Python e use `python3 fish_test.py duplex --entrada teste-fish.wav --saida resposta-fish.wav`. A entrada é enviada como PCM 24 kHz mono e repetida uma vez para tentar interromper. A resposta usa a frase fixa, sem um serviço externo de decisões. Veja a [API](https://docs.fish.audio/api-reference/endpoint/websocket/duplex-api-converse).
