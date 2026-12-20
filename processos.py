"""Execução local em grupos isolados, com cancelamento e prazo."""
import asyncio
import json
import os
import signal
from contextlib import asynccontextmanager, suppress

from audio import salvar


@asynccontextmanager
async def processo(cmd, prazo, *, entrada=False, saida=False, cwd=None, env=None):
    pipe = asyncio.subprocess.PIPE
    null = asyncio.subprocess.DEVNULL
    p = await asyncio.create_subprocess_exec(
        *cmd, start_new_session=True, cwd=cwd, env=env,
        stdin=pipe if entrada else null, stdout=pipe if saida else null)
    try:
        async with asyncio.timeout(prazo):
            yield p
            if await p.wait():
                raise RuntimeError(f"{cmd[0]} terminou com código {p.returncode}")
    except TimeoutError as erro:
        raise TimeoutError(f"{cmd[0]} excedeu {prazo} s") from erro
    finally:
        with suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGTERM)
        if p.returncode is None:
            with suppress(TimeoutError):
                await asyncio.wait_for(p.wait(), .15)
        with suppress(ProcessLookupError):
            os.killpg(p.pid, signal.SIGKILL)
        if p.stdout:
            await p.stdout.read()
        await p.wait()


async def executar(cmd, prazo, **kwargs):
    async with processo(cmd, prazo, **kwargs) as p:
        await p.wait()


def ambiente():
    return {k: os.environ[k] for k in ('HOME', 'PATH', 'LANG', 'LD_LIBRARY_PATH',
            'CUDA_VISIBLE_DEVICES', 'XDG_RUNTIME_DIR', 'CLAUDE_CONFIG_DIR')
            if k in os.environ}


async def agente(texto, pasta):
    cmd = ['claude', '-p', '--tools', '', '--no-session-persistence',
           '--system-prompt', 'Responda em português em duas frases curtas.']
    async with processo(cmd, 90, entrada=True, saida=True,
                        cwd=pasta, env=ambiente()) as p:
        out, _ = await p.communicate(texto.encode())
    return out.decode().strip()


class Vox:
    def __init__(self, args):
        self.raiz = args.arckhevox.expanduser().absolute()
        self.python = args.python_vox.expanduser().absolute()
        self.modelo = args.whisper.expanduser().absolute()
        self.fila = args.fila_gpu.expanduser().absolute() if args.fila_gpu else None
        for path in [self.python, self.modelo, self.raiz / 'tts_direct.py',
                     self.raiz / 'whisper_gpu_worker.py', self.fila]:
            if path and not path.is_file():
                raise ValueError(f"Arquivo local ausente: {path}")

    async def rodar(self, pasta, script, *args):
        cmd = [self.python, self.raiz / script, '--lang', 'pt', *args]
        if self.fila:
            cmd = [self.fila, 'gpu', 'voz-que-escuta', '--',
                   'timeout', '--foreground', '180', *cmd]
        env = dict(ambiente(), TMPDIR=str(pasta), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   CHATTERBOX_PYTHON=str(self.python), GPU_ESPERA_MIN='15',
                   FILA_ROTINA='0', PYTHONDONTWRITEBYTECODE='1')
        await executar(cmd, 1110 if self.fila else 180, env=env or ambiente())

    async def ouvir(self, pcm, pasta):
        wav = pasta / 'entrada.wav'
        salvar(wav, pcm)
        saida = pasta / 'texto.json'
        await self.rodar(pasta, 'whisper_gpu_worker.py', '--model', self.modelo,
                         '--audio', wav, '--output-json', saida)
        segmentos = json.loads(saida.read_text())['segments']
        return ' '.join(s['text'].strip() for s in segmentos).strip()

    async def falar(self, texto, pasta):
        await self.rodar(pasta.parent, 'tts_direct.py', '--engine', 'chatterbox',
                         '--text=' + texto, '--outdir', pasta)
        return pasta / 'generated.wav'
