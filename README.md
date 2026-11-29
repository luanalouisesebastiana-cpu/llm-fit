<p align="center">
  <img src="assets/banner.png" alt="llm-fit — LLM Fit Checker" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/dependencies-zero-brightgreen" alt="Zero dependencies">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="MIT License">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey" alt="Windows | Linux | macOS">
  <img src="https://img.shields.io/badge/tests-26%20passing-brightgreen" alt="26 tests passing">
</p>

# llm-fit — LLM Fit Checker

**Will it run on your PC?** `llm-fit` detects your **real** hardware — total RAM, CPU, GPU and VRAM — and cross-checks it against a catalog of 20 real open-source LLMs with their **real GGUF file sizes**, then tells you, model by model:

- ✅ **roda bem** (runs well) · ⚠️ **no limite** (tight) · 🐌 **arrastando** (crawling) · ❌ **não roda** (won't run)
- where it runs: **GPU**, **GPU+CPU (hybrid)** or **CPU only**
- an honest estimated speed range in tokens/second
- the best model for your machine, with the ready-to-paste `ollama run ...` command

No more downloading 40 GB of weights only to find out they don't fit.

## Para que serve

A web version of this idea can only *guess* your hardware — browsers can't read your real RAM or VRAM. `llm-fit` runs **on your machine**, so it reads the real numbers:

| What | How it detects (stdlib only) |
|---|---|
| RAM | Windows: `GlobalMemoryStatusEx` (ctypes) · Linux: `/proc/meminfo` · macOS: `sysctl hw.memsize` |
| CPU | name + physical/logical cores, per-OS, with graceful fallbacks |
| GPU NVIDIA | `nvidia-smi` — real name and real VRAM |
| GPU on Windows (non-NVIDIA) | PowerShell/CIM `Win32_VideoController` + the 64-bit registry value `HardwareInformation.qwMemorySize` (WMI's `AdapterRAM` is a 32-bit field that caps at 4 GB, so it is never trusted alone) |
| GPU on Linux | `lspci` (name; VRAM honestly reported as unknown) |

If nothing can be detected, the tool says so — it never invents a number.

## Instalação

### Windows — via pip (com Python 3.10+)

```bat
git clone https://github.com/luanalouisesebastiana-cpu/llm-fit.git
cd llm-fit
pip install .
llm-fit
```

### Windows — executável `.exe` (pra quem não tem Python)

Alguém com Python gera o executável uma vez:

```bat
build-exe.bat
```

Isso usa o [PyInstaller](https://pyinstaller.org) (extra de build, **não** é dependência do llm-fit) e gera `dist\llm-fit.exe`. Depois é só distribuir esse único arquivo: a pessoa dá dois cliques / roda no terminal, sem instalar nada.

### Linux / macOS

```bash
git clone https://github.com/luanalouisesebastiana-cpu/llm-fit.git
cd llm-fit
pip install .
llm-fit
```

Sem instalar, direto do código-fonte:

```bash
python -m llm_fit
```

## Como usar

```bash
llm-fit                    # relatório completo no terminal
llm-fit --quant Q5_K_M     # avalia outra quantização (Q4_K_M, Q5_K_M, Q8_0)
llm-fit --json             # saída JSON, pra scripts e outras ferramentas
llm-fit --gui              # janelinha gráfica (Tkinter, biblioteca padrão)
llm-fit --ram-gb 16 --vram-gb 4   # "e se...?" — simula outro hardware
llm-fit --no-color         # sem cores ANSI (ou defina NO_COLOR=1)
```

## Exemplo de saída (real)

Saída real do comando `python -m llm_fit`, rodada numa VM Linux (EPYC, ~8 GB de RAM, sem GPU detectada) — o arquivo completo está em [`assets/exemplo-saida.txt`](assets/exemplo-saida.txt):

```text
====================================================================
llm-fit — LLM Fit Checker
Sua máquina aguenta qual modelo de IA open-source?
====================================================================

HARDWARE DETECTADO
  Sistema : Linux 7.0.0-44-generic
  CPU     : AMD EPYC 9D25 126-Core Processor · 4 núcleos lógicos (4 físicos)
  RAM     : 8.3 GB
  GPU     : não identificada (conta feita só com CPU/RAM)

VEREDITOS (quantização Q4_K_M)
  MODELO                          GGUF  VEREDITO   ONDE RODA              VELOCIDADE EST.
  ----------------------------------------------------------------
  Llama 3.2 1B                    0.8G  roda bem   CPU                    ~12.6–28.0 tok/s
  Gemma 2 2B                      1.7G  roda bem   CPU                    ~8.4–19.6 tok/s
  Llama 3.2 3B                    2.0G  roda bem   CPU                    ~8.4–19.6 tok/s
  Phi-3.5 Mini 3.8B               2.4G  roda bem   CPU                    ~8.4–19.6 tok/s
  Mistral 7B                      4.4G  no limite  CPU                    ~4.2–9.8 tok/s
  Qwen 2.5 7B                     4.7G  no limite  CPU                    ~4.2–9.8 tok/s
  DeepSeek-R1 7B (distill)        4.7G  no limite  CPU                    ~4.2–9.8 tok/s
  Llama 3.1 8B                    4.9G  no limite  CPU                    ~4.2–9.8 tok/s
  Gemma 2 9B                      5.8G  não roda   —                      —
  ...
  Qwen 2.5 72B                   47.4G  não roda   —                      —

MELHOR MODELO PRA SUA MÁQUINA
   Phi-3.5 Mini 3.8B — roda bem (CPU · ~8.4–19.6 tok/s estimados)
  Rode com:  ollama run phi3.5:3.8b
```

E num desktop comum de **32 GB de RAM + GPU de 8 GB** (`llm-fit --ram-gb 32 --vram-gb 8`, saída completa em [`assets/exemplo-saida-pc-generico.txt`](assets/exemplo-saida-pc-generico.txt)) o melhor modelo sai como **Gemma 2 27B** em modo híbrido GPU+CPU — e o Mixtral 8x7B, com seus ~26 GB de GGUF, **não roda**: é exatamente a conta que poupa o download inútil.

## Como a conta é feita

Regra de bolso, por modelo e quantização:

```text
necessário  = tamanho do GGUF + ~10% + ~0,6 GB   (runtime + cache KV/contexto)
VRAM útil   = VRAM total × 0,95
RAM útil    = RAM total − max(2 GB, 20% da RAM)   (o sistema operacional precisa viver)
```

- `necessário ≤ VRAM útil` → roda na **GPU**
- senão, `necessário ≤ RAM útil` → roda na **CPU**, ou **híbrido GPU+CPU** quando há GPU real mas o modelo só cabe parcialmente nela
- senão → **não roda**, e o relatório diz quantos GB faltam

Tamanhos de referência dos pesos (só os pesos, antes do overhead): **Q4_K_M ≈ 0,55 GB por bilhão de parâmetros**, Q5_K_M ≈ 0,66, Q8_0 ≈ 1,02. É por isso que um modelo de 27B em Q4_K_M (~16 GB de arquivo) não cabe numa máquina de 16 GB de RAM: sobram o sistema operacional, o runtime e o cache — a conta não fecha, e o llm-fit mostra isso antes do download.

Os vereditos combinam **folga de memória** e **velocidade estimada**: cabe mas com menos de 15% de folga → *no limite*; velocidade média estimada abaixo de ~5 tok/s → *arrastando*.

## Estrutura do repo

```text
llm-fit/
├── llm_fit/
│   ├── detect.py    # detecção real de hardware (parsers puros e testáveis)
│   ├── catalog.py   # 20 modelos reais, tamanhos GGUF reais por quantização
│   ├── engine.py    # motor de veredito (GPU / híbrido / CPU, velocidade, melhor modelo)
│   ├── report.py    # relatório de terminal (texto puro, ANSI opcional)
│   ├── gui.py       # interface Tkinter fina — nenhuma lógica mora aqui
│   └── cli.py       # argparse: --json, --gui, --quant, --ram-gb, --vram-gb
├── tests/           # unittest da biblioteca padrão (26 testes)
├── assets/          # banner + saídas reais de exemplo
├── app.py           # launcher pro PyInstaller
├── build-exe.bat    # gera dist\llm-fit.exe no Windows
├── pyproject.toml   # pacote pip, zero dependências
└── LICENSE          # MIT
```

## Testes

```bash
python -m unittest discover -s tests
# Ran 26 tests — OK
```

A suíte cobre o motor de veredito (máquina fraca × máquina forte × uma máquina intermediária genérica), o parsing da detecção com dados simulados (meminfo, cpuinfo, nvidia-smi, PowerShell, lspci) e a sanidade do catálogo (tamanhos crescem com a precisão da quantização e batem com a regra de bolso por parâmetro).

## Limites honestos

- **VRAM de GPU não-NVIDIA no Windows pode vir incompleta.** O caminho principal é o registro (`qwMemorySize`, 64-bit); se ele não estiver acessível, sobra o `AdapterRAM` do WMI, que trava em 4 GB. Nesse caso, use `--vram-gb` com o valor real da sua placa.
- **No Linux, `lspci` não informa VRAM** — GPUs não-NVIDIA entram pelo nome, sem VRAM, e a conta cai pra RAM/CPU (ou use `--vram-gb`).
- **macOS**: detecção de RAM/CPU ok; em Apple Silicon a memória é unificada, então a conta é feita sobre a RAM.
- **Velocidades são faixas estimadas**, calibradas por números típicos de llama.cpp/Ollama em hardware de consumo — não são benchmark. Placas antigas tendem a ficar na parte de baixo da faixa.
- Os tamanhos GGUF são os dos builds oficiais/comunidade usuais e podem variar alguns % entre fontes de quantização.

## Licença

[MIT](LICENSE) — use, copie, modifique e distribua à vontade.
