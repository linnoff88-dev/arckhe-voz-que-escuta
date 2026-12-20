"""Voz que escuta — protótipo de interrupção por energia."""
import argparse
import asyncio
import json
import signal
import sys
import tempfile
import textwrap
import time
import wave
from datetime import datetime
from pathlib import Path

import audio
from audio import Detector, MS, N, ZERO, salvar, tom
from processos import Vox, agente, executar, processo


def agora():
    return time.monotonic_ns()


def ms(a, b):
    return round((b - a) / 1e6, 3)


def partes(texto):
    return textwrap.wrap(' '.join(texto.split())[:1200], width=100)


class Sessao:
    def __init__(self, args, grupo):
        self.args = args
        self.grupo = grupo
        self.live = args.modo == 'live'
        self.vox = Vox(args) if self.live or args.real else None
        self.det = Detector(args.limiar, args.limite)
        self.pronto = asyncio.Event()
        self.tarefa = None
        self.dados = None
        self.cortes = set()

    async def tocar(self, wav, abertura=False):
        if self.live:
            cmd = (['aplay', '-q', wav] if self.args.player == 'aplay' else
                   ['ffplay', '-loglevel', 'error', '-autoexit', '-nodisp', wav])
            await executar(cmd, 120)
            return
        cmd = [sys.executable, audio.__file__, wav, 'loop' if abertura else 'uma']
        async with processo(cmd, 120, saida=True) as p:
            async with asyncio.timeout(5):
                primeiro = int(await p.stdout.readline())
            if abertura:
                self.pronto.set()
            elif 'resposta_ms' not in self.dados:
                self.dados.update(resposta_ms=ms(self.det.ultimo, primeiro),
                                  apos_fechamento_ms=ms(self.fechou, primeiro))
            await p.wait()

    async def falar(self, texto, pasta):
        for i, parte in enumerate(partes(texto)):
            if self.vox:
                wav = await self.vox.falar(parte, pasta / str(i))
            else:
                wav = pasta / 'eco.wav'
                salvar(wav, tom(.16))
            await self.tocar(wav)

    async def responder(self, pcm, dados, pendentes):
        if pendentes:
            await asyncio.gather(*(asyncio.shield(t) for t in pendentes))
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            texto = await self.vox.ouvir(pcm, pasta) if self.vox else 'eco simulado'
            if not texto:
                raise ValueError('Whisper retornou texto vazio')
            if self.args.agente == 'claude':
                texto = await agente(texto, pasta)
            if not partes(texto):
                raise ValueError('Resposta vazia')
            dados['texto_pronto_ms'] = ms(self.fechou, agora())
            if self.live:
                print('Resposta', texto, flush=True)
            await self.falar(texto, pasta)

    async def cancelar(self, anterior, dados, inicio, deteccao):
        try:
            await anterior
        except asyncio.CancelledError:
            fim = agora()
            dados.update(corte_ms=ms(inicio, fim), cancelamento_ms=ms(deteccao, fim))
            if self.live:
                print('Tarefa encerrada em', dados['cancelamento_ms'], 'ms', flush=True)

    def receber(self, frame):
        evento = self.det.passo(frame, agora())
        if evento == 'inicio':
            detectado = agora()
            self.dados = dict(deteccao_ms=ms(self.det.inicio, detectado))
            if self.tarefa and self.tarefa.cancel():
                corte = self.grupo.create_task(self.cancelar(
                    self.tarefa, self.dados, self.det.inicio, detectado))
                self.cortes.add(corte)
                corte.add_done_callback(self.cortes.discard)
                self.tarefa = None
        elif evento:
            self.fechou = agora()
            self.dados.update(fim=evento, fechamento_ms=ms(self.det.ultimo, self.fechou))
            self.tarefa = self.grupo.create_task(
                self.responder(self.det.pcm, self.dados, tuple(self.cortes)))
            return True
        return False

    async def bancada(self, pasta):
        path = pasta / 'injecao.wav'
        if self.args.wav:
            with wave.open(str(self.args.wav)) as w:
                if w.getnframes() > w.getframerate() * 90:
                    raise ValueError('Use WAV de até 90 segundos')
                if (w.getnchannels(), w.getsampwidth(), w.getframerate()) == (1, 2, 16000):
                    path = self.args.wav
                else:
                    await executar(['ffmpeg', '-v', 'error', '-nostdin', '-i',
                                    self.args.wav, '-ac', '1', '-ar', '16000',
                                    '-c:a', 'pcm_s16le', path], 15)
        else:
            salvar(path, ZERO * 12 + tom(.32) + ZERO * 20)
        fundo = pasta / 'fundo.wav'
        salvar(fundo, tom(1))
        self.tarefa = self.grupo.create_task(self.tocar(fundo, True))
        await self.pronto.wait()
        alvo = agora()
        with wave.open(str(path)) as w:
            for _ in range((w.getnframes() + N - 1) // N + 20):
                frame = w.readframes(N).ljust(len(ZERO), b'\0')
                alvo += MS * 1_000_000
                await asyncio.sleep(max(0, (alvo - agora()) / 1e9))
                if self.receber(frame):
                    break
            else:
                raise ValueError('Sem fala detectada. Confira o WAV e o limiar.')
        await self.tarefa
        if 'corte_ms' not in self.dados or 'resposta_ms' not in self.dados:
            raise RuntimeError('Medição incompleta')
        return dict(data=datetime.now().astimezone().isoformat(timespec='seconds'),
                    entrada='wav' if self.args.wav else 'tom',
                    motores='inemavox' if self.vox else 'simulados',
                    agente=self.args.agente, limiar=self.args.limiar,
                    limite_s=self.args.limite, quadro_ms=MS,
                    playback='subprocesso PCM sem saída de som',
                    acustica='não medida', **self.dados)

    async def microfone(self, pasta):
        cmd = ['arecord', '-q', '-D', self.args.dispositivo, '-t', 'raw',
               '-f', 'S16_LE', '-r', '16000', '-c', '1', '--period-time=20000']
        async with processo(cmd, self.args.duracao + 2, saida=True) as p:
            while True:
                try:
                    async with asyncio.timeout(5):
                        frame = await p.stdout.readexactly(len(ZERO))
                except asyncio.IncompleteReadError as erro:
                    raise RuntimeError('Captura encerrada. Confira arecord -l.') from erro
                if self.tarefa is None and self.dados is None:
                    print('Escutando. Use fones. Ctrl+C encerra.', flush=True)
                    self.tarefa = self.grupo.create_task(self.falar(
                        'Pode me interromper enquanto falo. Diga uma frase para testar.', pasta))
                self.receber(frame)


async def rodar(args):
    loop = asyncio.get_running_loop()
    loop.add_signal_handler(signal.SIGTERM, asyncio.current_task().cancel)
    with tempfile.TemporaryDirectory() as tmp:
        async with asyncio.TaskGroup() as grupo:
            sessao = Sessao(args, grupo)
            if args.modo == 'live':
                prazo = asyncio.timeout(args.duracao)
                try:
                    async with prazo:
                        await sessao.microfone(Path(tmp))
                except TimeoutError:
                    if not prazo.expired():
                        raise
                    if sessao.tarefa:
                        sessao.tarefa.cancel()
            else:
                return await sessao.bancada(Path(tmp))


TABELA = """Objetivo                   | Caminho           | O que exige
Integrar voz duplex paga   | Fish Audio Live   | conta, crédito e integração em tempo real
Conversar pelo celular     | Gemini Live       | app, conta Google, microfone e acesso compatível
Programar uma conversa     | OpenAI Realtime   | aplicação, credencial e faturamento da API
Cortar a voz por energia   | Local meio-duplex | Linux, fones, ALSA e inemavox para fala real

Google AI oferece benefícios e limites conforme o plano. Confira o Live na sua conta
e os benefícios do aplicativo antes de assinar. O kit não usa o plano como API.
Gemini Live e OpenAI Realtime: não testados pelo ARCKHÉ AI. Fish TTS e Duplex: ensaio com áudio gravado em 20/12/2026 (fish_test.py).
Local: bancada com Whisper e Chatterbox executada em 20/12/2026. Acústica não medida.
Links oficiais para conferir condições e disponibilidade:
https://docs.fish.audio/features/fish-realtime
https://support.google.com/gemini/answer/15274899
https://one.google.com/about/google-ai-plans/
https://developers.openai.com/api/docs/guides/realtime-conversations"""


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    modos = parser.add_subparsers(dest='modo', required=True)
    modos.add_parser('escolher')
    live = modos.add_parser('live')
    live.add_argument('--dispositivo', default='default')
    live.add_argument('--player', choices=['aplay', 'ffplay'], default='aplay')
    live.add_argument('--duracao', type=int, default=600, help='teto da sessão em segundos')
    bench = modos.add_parser('bancada')
    bench.add_argument('--wav', type=Path)
    bench.add_argument('--real', action='store_true', help='usar Whisper e Chatterbox locais')
    for sub in (live, bench):
        sub.add_argument('--limiar', type=float, default=.025, help='RMS normalizado')
        sub.add_argument('--limite', type=int, default=15, help='segundos de fala')
        sub.add_argument('--agente', choices=['eco', 'claude'], default='eco')
        sub.add_argument('--inemavox', type=Path, default=Path('~/projetos/inemavox'))
        sub.add_argument('--python-vox', type=Path, default=Path('~/miniconda3/envs/chatterbox/bin/python3'))
        sub.add_argument('--whisper', type=Path, default=Path('~/.cache/whisper/large-v3.pt'))
        sub.add_argument('--fila-gpu', type=Path)
    args = parser.parse_args()
    if args.modo == 'escolher':
        print(TABELA)
        return
    if args.modo == 'bancada':
        if args.real and not args.wav:
            parser.error('--real exige --wav')
        if not args.real and args.agente != 'eco':
            parser.error('Agente externo exige --real na bancada')
    elif args.duracao < 1:
        parser.error('Duração inválida')
    try:
        resultado = asyncio.run(rodar(args))
        if resultado:
            print(json.dumps(resultado, ensure_ascii=False, indent=2))
    except (KeyboardInterrupt, asyncio.CancelledError):
        return 130
    except Exception as erro:
        while isinstance(erro, ExceptionGroup):
            erro = erro.exceptions[0]
        print('Erro:', erro, file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(cli())
