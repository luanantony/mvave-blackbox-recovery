# M-VAVE BlackBox Recovery (RP2040)

**🇧🇷 [Português](#-português) · 🇺🇸 [English](#-english)**

Recupere uma pedaleira **M-VAVE BlackBox** "brickada" (presa no modo *PD40 BOOT Recovery*, sem ligar, ou com firmware errado) e volte para o **firmware original V23**, usando uma placa **RP2040-Zero** de poucos reais e 3 fios.

Recover a bricked **M-VAVE BlackBox** guitar pedal (stuck in *PD40 BOOT Recovery*, not booting, or running the wrong firmware) back to the **original V23 firmware**, using a cheap **RP2040-Zero** board and 3 wires.

![Visão geral / Overview](docs/img/01-visao-geral.svg)

> [!WARNING]
> Projeto independente, **sem nenhuma ligação com a M-VAVE / Cuvave**. Use por sua conta e risco. Abrir/modificar o equipamento pode anular a garantia.
> Independent project, **not affiliated with M-VAVE / Cuvave**. Use at your own risk. Opening or modifying the device may void the warranty.

---

## 🇧🇷 Português

### Índice

1. [Quando usar](#quando-usar)
2. [Como funciona](#como-funciona)
3. [Material necessário](#material-necessário)
4. [Passo 1: Preparar o cabo USB-C](#passo-1-preparar-o-cabo-usb-c)
5. [Passo 2: Soldar os fios na RP2040-Zero](#passo-2-soldar-os-fios-na-rp2040-zero)
6. [Passo 3: Gravar o arquivo .uf2 na RP2040-Zero](#passo-3-gravar-o-arquivo-uf2-na-rp2040-zero)
7. [Passo 4: Baixar o firmware oficial V23](#passo-4-baixar-o-firmware-oficial-v23)
8. [Passo 5: Instalar o Python](#passo-5-instalar-o-python)
9. [Passo 6: Testar](#passo-6-testar)
10. [Passo 7: Restaurar a BlackBox](#passo-7-restaurar-a-blackbox)
11. [Tabela dos LEDs](#tabela-dos-leds)
12. [Problemas comuns](#problemas-comuns)
13. [O que tem neste repositório](#o-que-tem-neste-repositório)
14. [Segurança: o que o programa nunca faz](#segurança-o-que-o-programa-nunca-faz)
15. [Créditos e licenças](#créditos-e-licenças)

### Quando usar

Use este método se a sua BlackBox:

- só aparece no Windows como **"PD40 BOOT Recovery"** (USB `VID_3654 PID_7940`) e some depois de uns 2 segundos;
- não liga mais depois de uma atualização ou de um firmware modificado;
- mostra no **M-UPGRADE** a mensagem *"Firmware format does not match the device upgrade protocol"* quando você tenta gravar um `.fwsc`.

O modo PD40 só aceita pacotes `.mrec`, que a M-VAVE não publica. Este método passa por cima disso: entra no **bootloader da ROM do chip** (JieLi AC791N / WL82), que não pode ser apagado, e regrava a área do aplicativo com a V23 original.

### Como funciona

1. A RP2040-Zero fica entre o PC e a BlackBox, ligada só nos pinos de dados do USB (D+, D−) e no GND.
2. Quando você liga a BlackBox, a RP2040 envia nos fios de dados a "chave" que faz a ROM do chip abrir o modo de gravação (**UBOOT**).
3. A RP2040 vira o "host USB" da BlackBox e carrega o loader de flash da JieLi.
4. O programa no PC faz **backup completo** (1 MiB, lido duas vezes e comparado), compara com a V23 oficial e grava **só os setores diferentes**, conferindo cada um.
5. Tudo é lido de novo e verificado. A BlackBox reinicia já na V23.

O endereço MAC, as configurações e os presets do usuário (área `0x9F000–0xFFFFF`) e o bootloader (`0x00000–0x05FFF`) **não são tocados**.

### Material necessário

| Item | Observação |
|---|---|
| **RP2040-Zero** (Waveshare ou clone) | Precisa ter o LED RGB no GP16 para a versão com LED. Outra placa RP2040 (ex.: Raspberry Pi Pico) funciona com o arquivo `sem-led`. |
| **Cabo USB-A → USB-C que passe dados** | Será cortado. Alternativa: uma placa *breakout* USB-C macho. |
| Cabo USB para ligar a RP2040-Zero no PC | O mesmo que você usaria num celular (USB-C). |
| Ferro de solda, solda com fluxo, fita isolante ou termo-retrátil | Ferro em ~330 °C. |
| Multímetro | Recomendado, para conferir as cores dos fios e se não há curto. |
| PC com **Windows 10/11** | O script é Python e também funciona em Linux/macOS rodando `python programa/restaurar_v23.py restore`. |

### Passo 1: Preparar o cabo USB-C

![Preparar o cabo](docs/img/03-cabo-usb.svg)

1. Pegue um cabo USB-A → USB-C. A ponta **USB-C** é a que vai na BlackBox.
2. **Antes de cortar**, use o multímetro em continuidade para descobrir qual fio vai em qual pino da ponta USB-A. Normalmente:

   | Pino USB-A | Sinal | Cor comum |
   |---|---|---|
   | 1 (externo) | 5V / VBUS | 🔴 vermelho |
   | 2 (meio) | D− | ⚪ branco |
   | 3 (meio) | D+ | 🟢 verde |
   | 4 (externo) | GND | ⚫ preto |

   Alguns cabos usam outras cores. **Confie no multímetro, não na cor.**
3. Corte a ponta USB-A fora e desencape uns 5 mm dos fios **verde, branco e preto**. Estanhe as pontas.
4. **Corte e isole o fio vermelho (5V).** Ele não é usado. A BlackBox funciona pela bateria dela.

### Passo 2: Soldar os fios na RP2040-Zero

![Pinos da RP2040-Zero](docs/img/02-rp2040-zero-pinos.svg)

| Fio do cabo | Sinal | Pino da RP2040-Zero |
|---|---|---|
| 🟢 verde | D+ | **GP0** |
| ⚪ branco | D− | **GP1** |
| ⚫ preto | GND | **GND** |
| 🔴 vermelho | 5V / VBUS | **NÃO LIGAR** (isolar) |

![Passo a passo da solda](docs/img/04-solda.svg)

1. Coloque um pouco de solda nos furos **GP0**, **GP1** e **GND**.
2. Encoste cada fio estanhado no furo certo e aqueça até a solda escorrer. Uns 2 segundos bastam.
3. Prenda os fios na placa com fita ou termo-retrátil para não arrancar as soldas.
4. Com o multímetro, confira que **não há curto** entre GP0, GP1 e GND, e que cada pino tem continuidade até o pino certo do conector USB-C.

> [!CAUTION]
> Nunca ligue o **5V** nem o **3V3** da RP2040 na BlackBox. Os pinos de dados da RP2040 trabalham em 3,3 V, que é o nível certo para o D+/D− do USB.

> 📷 Se você fizer o seu, mande fotos reais por *Pull Request* ou *Issue* para ajudar quem vem depois!

### Passo 3: Gravar o arquivo .uf2 na RP2040-Zero

![Modo BOOT e cópia do UF2](docs/img/05-modo-boot-uf2.svg)

1. Baixe este repositório: botão verde **Code → Download ZIP** e extraia em uma pasta (ex.: `Área de Trabalho\mvave-blackbox-recovery`).
2. **Segure o botão BOOT** da RP2040-Zero.
3. Com o botão apertado, ligue a RP2040-Zero no PC pelo USB-C dela. Depois solte o botão.
4. Aparece no Windows um "pendrive" chamado **RPI-RP2**.
5. Arraste o arquivo **`firmware_rp2040/blackbox-v23-transporter-led.uf2`** para dentro do RPI-RP2.
6. O drive fecha sozinho e o LED da placa acende **azul**. Pronto, a RP2040 está preparada (isso é feito uma vez só).

Qual arquivo usar:

| Arquivo | Para qual placa |
|---|---|
| `blackbox-v23-transporter-led.uf2` | **RP2040-Zero** (Waveshare): mostra o progresso no LED RGB. **Recomendado.** |
| `blackbox-v23-transporter-sem-led.uf2` | Qualquer outra RP2040 (Pico etc.). Mesmos pinos GP0/GP1/GND, sem LED de status. |

No Gerenciador de Dispositivos aparecem **duas portas COM** novas (console e dados). É normal.

### Passo 4: Baixar o firmware oficial V23

Este repositório **não** distribui o firmware da M-VAVE. Baixe o firmware oficial **"BlackBox v23"** (arquivo `.fwsc`) nos canais oficiais da M-VAVE e coloque o arquivo na pasta **`firmware_blackbox/`**.

O nome do arquivo não importa. O programa confere se é exatamente a V23 original pelo SHA-256:

```
67b087c9bd2aae98f09d63d70a6ab7fbe54826c4389b0dc874a4f183ab84415c
```

Se o arquivo for outro (outra versão, corrompido, modificado), o programa **para sem gravar nada**.

### Passo 5: Instalar o Python

1. Instale o **Python 3.10 ou mais novo** em <https://www.python.org/downloads/>.
2. Na primeira tela do instalador, marque **"Add python.exe to PATH"**.
3. Na primeira vez que você abrir um dos arquivos `.bat`, ele instala sozinho a biblioteca `pyserial` na pasta `programa/_libs` (precisa de internet só nessa hora).

### Passo 6: Testar

Dê dois cliques em **`1_TESTAR_RP2040.bat`**. Ele não grava nada. O certo é aparecer:

```
Firmware oficial: ... (BlackBox_023) -> imagem de 651264 B verificada
SELFTEST OK:
...
console=COM4  data=COM5
```

Os números das COM mudam de PC para PC. Se aparecer erro, veja [Problemas comuns](#problemas-comuns).

### Passo 7: Restaurar a BlackBox

1. **Feche o M-UPGRADE** e qualquer programa MIDI/áudio que use a pedaleira.
2. Deixe a BlackBox **DESLIGADA** (chave de energia em OFF). Ela precisa ter bateria.
3. Ligue o cabo USB-C (com os 3 fios) na BlackBox. A RP2040-Zero fica ligada no PC, com o LED **azul**.
4. Dê dois cliques em **`2_RESTAURAR_V23.bat`** e aperte uma tecla.
5. Quando o programa pedir, **LIGUE a BlackBox**. O LED pisca **vermelho**, depois fica **amarelo**, **branco** e **verde**.
6. O programa faz o backup (LED **ciano**), compara com a V23 e mostra quantos setores vão ser gravados.
7. Digite **`SIM`** e aperte Enter para confirmar.
8. A gravação leva por volta de 1 minuto (LED **roxo piscando**). **Não desconecte nada.**
9. No fim aparece **`CONCLUIDO!`** e o LED fica **verde piscando**. A BlackBox reinicia sozinha na V23.
10. Desligue a BlackBox, tire o cabo da RP2040 e ligue de novo normalmente. Depois disso o M-UPGRADE volta a enxergar a pedaleira e você pode atualizar pelo caminho oficial.

Se o LED ficar **vermelho fixo** logo depois de ligar a BlackBox, ela iniciou o firmware normal (a chave caiu fora do instante certo). **Desligue a BlackBox**: a RP2040 volta a piscar sozinha. Ligue de novo. Pode levar 2 ou 3 tentativas, sem desconectar nada e sem fechar o programa.

Se o programa não conseguir entrar no modo de gravação em 5 minutos, ele desiste sem gravar. Desligue a BlackBox e tente de novo.

O backup completo fica em `backups/<data_hora>/`. **Guarde e não publique esses arquivos**: eles têm o MAC e dados únicos da sua pedaleira.

Para só fazer o backup, sem gravar nada, use **`3_SO_BACKUP.bat`**.

Para regravar **todos os 153 setores** da V23, mesmo que a pedaleira já esteja na V23, use **`4_REGRAVAR_TUDO_V23.bat`**. Ele faz o mesmo backup duplo, pede `SIM` e verifica tudo no fim.

### Tabela dos LEDs

![Tabela dos LEDs](docs/img/06-leds.svg)

| LED | Significado | O que fazer |
|---|---|---|
| 🔵 Azul | RP2040 ligada e aguardando (ou a BlackBox desconectou) | Rodar o `.bat` / ligar a BlackBox |
| 🔴 Vermelho **piscando** | Enviando a chave para a ROM da BlackBox | Ligar a BlackBox agora |
| 🟡 Amarelo | A BlackBox aceitou a chave (ACK) | Aguardar |
| ⚪ Branco | A RP2040 assumiu o USB da BlackBox | Aguardar |
| 🟢 Verde fixo | Modo de gravação (UBOOT) pronto | Aguardar |
| 🩵 Ciano | Lendo a flash (backup ou verificação) | Aguardar |
| 🟣 Roxo **piscando** | Gravando os setores | **Não desconectar** |
| 🟢 Verde **piscando** | **Concluído!** BlackBox reiniciada na V23 | Pode desconectar |
| 🔴 Vermelho **fixo** | A BlackBox ligou no firmware normal, ou a RP2040 espera você desligá-la | **Desligar a BlackBox**; quando o LED voltar a piscar, ligar de novo |
| 🔴 Vermelho **fixo** durante leitura/gravação | Falha em alguma etapa | Ler a mensagem no terminal |

### Problemas comuns

| Problema | Solução |
|---|---|
| `Python 3.10 ou mais novo nao encontrado` | Instale o Python e marque "Add python.exe to PATH". Feche e abra o `.bat` de novo. |
| `firmware oficial V23 nao encontrado` | Coloque o `.fwsc` da V23 na pasta `firmware_blackbox/`. |
| `SHA-256 ... nao confere` | O `.fwsc` não é a V23 original. Baixe de novo nos canais oficiais. |
| A RP2040 não aparece (nenhuma COM) | Grave o `.uf2` de novo (Passo 3). Troque o cabo, alguns só carregam e não passam dados. |
| LED fica piscando vermelho e nunca fica amarelo | Confira D+ no GP0 e D− no GP1 (não inverta), confira o GND. Desligue a BlackBox, espere 5 s e ligue de novo. Bateria fraca também atrapalha. |
| Erro de porta COM ocupada | Feche o M-UPGRADE, o Thonny, monitores seriais e o Arduino IDE. |
| `a area de boot ... difere da V23` | O bootloader da sua BlackBox não é o da V23. O programa para por segurança. Abra uma *Issue* com o log da pasta `backups/`. |
| Vermelho fixo logo depois de ligar a BlackBox | A pedaleira iniciou o firmware normal. Desligue a BlackBox, espere o LED voltar a piscar e ligue de novo. |
| Vermelho fixo durante a gravação | Não desligue nada, rode o `2_RESTAURAR_V23.bat` de novo. Ele recomeça a partir do que estiver diferente. |

### O que tem neste repositório

```
1_TESTAR_RP2040.bat          teste (não grava nada)
2_RESTAURAR_V23.bat          restauração completa da V23
3_SO_BACKUP.bat              só backup de 1 MiB
4_REGRAVAR_TUDO_V23.bat      regrava os 153 setores mesmo se já estiver na V23
firmware_rp2040/             arquivos .uf2 prontos para a RP2040
firmware_blackbox/           coloque aqui o .fwsc oficial da V23
programa/restaurar_v23.py    programa principal (backup, comparação, gravação, verificação)
programa/fwsc_extract.py     extrai a imagem de flash de dentro do .fwsc
rp2040-firmware-src/         código-fonte do firmware da RP2040 (fm1-transporter + LED)
docs/img/                    ilustrações
```

Uso pela linha de comando (qualquer sistema):

```
python -m pip install pyserial
python programa/restaurar_v23.py selftest     # confere o .fwsc
python programa/restaurar_v23.py ports        # acha a RP2040
python programa/restaurar_v23.py dump         # só backup
python programa/restaurar_v23.py restore      # backup + restauração
python programa/restaurar_v23.py restore --tudo      # regrava todos os setores
python programa/restaurar_v23.py restore --fwsc "caminho/BlackBox v23.fwsc"
```

<details>
<summary>Recompilar o firmware da RP2040 (opcional)</summary>

Precisa de pico-sdk 2.x, ARM GCC, CMake e Ninja, e do `wl82loader.bin` do [jl-uboot-tool](https://github.com/kagaimiq/jl-uboot-tool) (`data/loaderblobs/usb/wl82loader.bin`).

```
cd rp2040-firmware-src
git clone https://github.com/sekigon-gonnoc/Pico-PIO-USB lib/Pico-PIO-USB   # se a pasta estiver vazia
cmake -B build -G Ninja -DPICO_BOARD=waveshare_rp2040_zero -DFM1T_LOADER_BIN=/caminho/wl82loader.bin
cmake --build build
```

O LED só é ativado com `PICO_BOARD=waveshare_rp2040_zero`.
</details>

<details>
<summary>Detalhes técnicos</summary>

- SoC: JieLi **AC791N / WL82** (chip ID `0x07910040`, chip key `0x980F`), flash de 1 MiB (JEDEC `EB6014`).
- Entrada na ROM: chave USB `0x16EF` enviada em D+ (clock) / D− (dados), seguida de pulsos tipo SOF até o host PIO-USB assumir.
- Mapa da flash V23: `0x00000–0x05FFF` boot + isd_config · `0x06000–0x9EFFF` aplicativo · `0x9F000–0xBDFFF` VM · `0xBE000` BTIF · `0xBF000–0xFEFFF` USR · `0xFF000` key_mac.
- O firmware da RP2040 recusa gravar fora de `0x6000–0x9F000`.
- O `.fwsc` é um container UFW da JieLi com um byte marcador a cada 0x30 bytes nos 20 primeiros blocos. Cabeçalho e lista de arquivos usam a cifra ENC (chave CRC16 rolante `0xFFFF`). O `flash.bin` de dentro dele (651 264 B, SHA-256 `74f29900…0dfd`) é a imagem gravada.
</details>

### Segurança: o que o programa nunca faz

- Nunca grava sem antes ter um backup completo lido duas vezes e idêntico.
- Nunca grava se o `.fwsc` não for exatamente a V23 original (SHA-256).
- Nunca grava se o bootloader da sua pedaleira não for igual ao da V23.
- Nunca toca no bootloader (`0x00000–0x05FFF`) nem nos dados do usuário/MAC (`0x9F000–0xFFFFF`). O firmware da RP2040 também bloqueia isso.
- Pede confirmação (`SIM`) antes de gravar e confere cada setor depois.

### Créditos e licenças

- **[FM-1-transporter](https://github.com/kurogedelic/FM-1-transporter)** © 2026 kurogedelic, MIT: base do firmware da RP2040 (código em `rp2040-firmware-src/`, licença original mantida). Este repositório acrescenta o LED de status, uma espera curta (20 ms) depois de respostas falsas na chave e uma nova chave automática quando a pedaleira liga no firmware normal e é desligada.
- **[jl-uboot-tool](https://github.com/kagaimiq/jl-uboot-tool)** de kagaimiq: o `wl82loader.bin` (loader de flash da JieLi) vai embutido nos `.uf2` prontos, e algumas rotinas foram portadas dele.
- **[Pico-PIO-USB](https://github.com/sekigon-gonnoc/Pico-PIO-USB)** de sekigon-gonnoc, MIT.
- Formato UFW/ENC da JieLi documentado pela comunidade (kagaimiq, jl-misctools).
- Scripts deste repositório (`programa/`, `.bat`): **GPL-3.0** (ver `LICENSE`).
- M-VAVE, BlackBox e JieLi são marcas de seus donos. O firmware da BlackBox pertence à M-VAVE e não é distribuído aqui.

---

## 🇺🇸 English

### Contents

1. [When to use it](#when-to-use-it)
2. [How it works](#how-it-works)
3. [What you need](#what-you-need)
4. [Step 1: Prepare the USB-C cable](#step-1-prepare-the-usb-c-cable)
5. [Step 2: Solder the wires to the RP2040-Zero](#step-2-solder-the-wires-to-the-rp2040-zero)
6. [Step 3: Flash the .uf2 file to the RP2040-Zero](#step-3-flash-the-uf2-file-to-the-rp2040-zero)
7. [Step 4: Download the official V23 firmware](#step-4-download-the-official-v23-firmware)
8. [Step 5: Install Python](#step-5-install-python)
9. [Step 6: Test](#step-6-test)
10. [Step 7: Restore the BlackBox](#step-7-restore-the-blackbox)
11. [LED table](#led-table)
12. [Troubleshooting](#troubleshooting)
13. [Repository contents](#repository-contents)
14. [Safety: what the tool never does](#safety-what-the-tool-never-does)
15. [Credits and licenses](#credits-and-licenses)

### When to use it

Use this if your BlackBox:

- only shows up in Windows as **"PD40 BOOT Recovery"** (USB `VID_3654 PID_7940`) and disappears after about 2 seconds;
- no longer boots after an update or a modified firmware;
- makes **M-UPGRADE** say *"Firmware format does not match the device upgrade protocol"* when you try to flash a `.fwsc`.

PD40 mode only accepts `.mrec` packages, which M-VAVE does not publish. This method goes around it: it enters the chip's **mask-ROM bootloader** (JieLi AC791N / WL82), which cannot be erased, and rewrites the application area with the original V23.

### How it works

1. The RP2040-Zero sits between the PC and the BlackBox, connected only to the USB data lines (D+, D−) and GND.
2. When you power the BlackBox on, the RP2040 sends the "key" on the data lines that makes the chip's ROM open its flashing mode (**UBOOT**).
3. The RP2040 becomes the BlackBox's USB host and loads JieLi's flash loader.
4. The PC program makes a **full backup** (1 MiB, read twice and compared), compares it with the official V23 and writes **only the sectors that differ**, verifying each one.
5. Everything is read back and verified. The BlackBox restarts on V23.

The MAC address, user settings and presets (`0x9F000–0xFFFFF`) and the bootloader (`0x00000–0x05FFF`) are **never touched**.

### What you need

| Item | Notes |
|---|---|
| **RP2040-Zero** (Waveshare or clone) | Needs the RGB LED on GP16 for the LED build. Any other RP2040 board (e.g. Raspberry Pi Pico) works with the `sem-led` (no-LED) file. |
| **Data-capable USB-A → USB-C cable** | It will be cut. Alternative: a male USB-C breakout board. |
| USB cable to plug the RP2040-Zero into the PC | A regular USB-C phone cable. |
| Soldering iron, flux-core solder, tape or heat-shrink | Iron at ~330 °C. |
| Multimeter | Recommended, to check wire colours and shorts. |
| **Windows 10/11** PC | The script is Python and also runs on Linux/macOS with `python programa/restaurar_v23.py restore`. |

### Step 1: Prepare the USB-C cable

![Prepare the cable](docs/img/03-cabo-usb.svg)

1. Take a USB-A → USB-C cable. The **USB-C** end goes into the BlackBox.
2. **Before cutting**, use the multimeter in continuity mode to find which wire goes to which pin of the USB-A end. Usually:

   | USB-A pin | Signal | Usual colour |
   |---|---|---|
   | 1 (outer) | 5V / VBUS | 🔴 red |
   | 2 (middle) | D− | ⚪ white |
   | 3 (middle) | D+ | 🟢 green |
   | 4 (outer) | GND | ⚫ black |

   Some cables use other colours. **Trust the multimeter, not the colour.**
3. Cut off the USB-A end and strip about 5 mm of the **green, white and black** wires. Tin the ends.
4. **Cut and insulate the red (5V) wire.** It is not used. The BlackBox runs on its own battery.

### Step 2: Solder the wires to the RP2040-Zero

![RP2040-Zero pins](docs/img/02-rp2040-zero-pinos.svg)

| Cable wire | Signal | RP2040-Zero pin |
|---|---|---|
| 🟢 green | D+ | **GP0** |
| ⚪ white | D− | **GP1** |
| ⚫ black | GND | **GND** |
| 🔴 red | 5V / VBUS | **DO NOT CONNECT** (insulate) |

![Soldering steps](docs/img/04-solda.svg)

1. Put a little solder on the **GP0**, **GP1** and **GND** pads.
2. Hold each tinned wire on its pad and heat until the solder flows. About 2 seconds is enough.
3. Secure the wires to the board with tape or heat-shrink so the joints don't get pulled off.
4. With the multimeter, check there is **no short** between GP0, GP1 and GND, and that each pin has continuity to the right pin of the USB-C plug.

> [!CAUTION]
> Never connect the RP2040's **5V** or **3V3** to the BlackBox. The RP2040 data pins run at 3.3 V, which is the right level for USB D+/D−.

> 📷 If you build one, please send real photos via *Pull Request* or *Issue* to help the next person!

### Step 3: Flash the .uf2 file to the RP2040-Zero

![BOOT mode and UF2 copy](docs/img/05-modo-boot-uf2.svg)

1. Download this repository: green **Code → Download ZIP** button, then extract it to a folder.
2. **Hold the BOOT button** on the RP2040-Zero.
3. While holding it, plug the RP2040-Zero into the PC through its USB-C port. Then release the button.
4. A USB drive called **RPI-RP2** appears.
5. Drag **`firmware_rp2040/blackbox-v23-transporter-led.uf2`** onto RPI-RP2.
6. The drive closes by itself and the board LED turns **blue**. The RP2040 is ready (you only do this once).

Which file to use:

| File | Board |
|---|---|
| `blackbox-v23-transporter-led.uf2` | **RP2040-Zero** (Waveshare): shows progress on the RGB LED. **Recommended.** |
| `blackbox-v23-transporter-sem-led.uf2` | Any other RP2040 (Pico etc.). Same GP0/GP1/GND pins, no status LED. |

Two new **COM ports** (console and data) appear in Device Manager. That is expected.

### Step 4: Download the official V23 firmware

This repository does **not** redistribute M-VAVE's firmware. Download the official **"BlackBox v23"** firmware (`.fwsc` file) from M-VAVE's official channels and put it in the **`firmware_blackbox/`** folder.

The file name does not matter. The program checks that it is exactly the original V23 by SHA-256:

```
67b087c9bd2aae98f09d63d70a6ab7fbe54826c4389b0dc874a4f183ab84415c
```

If the file is anything else (another version, corrupted, modified), the program **stops without writing anything**.

### Step 5: Install Python

1. Install **Python 3.10 or newer** from <https://www.python.org/downloads/>.
2. On the installer's first screen, tick **"Add python.exe to PATH"**.
3. The first time you open one of the `.bat` files, it installs the `pyserial` library into `programa/_libs` by itself (internet needed only then).

### Step 6: Test

Double-click **`1_TESTAR_RP2040.bat`**. It writes nothing. You should see:

```
Firmware oficial: ... (BlackBox_023) -> imagem de 651264 B verificada
SELFTEST OK:
...
console=COM4  data=COM5
```

The COM numbers vary between PCs. If you get an error, see [Troubleshooting](#troubleshooting).

### Step 7: Restore the BlackBox

1. **Close M-UPGRADE** and any MIDI/audio app using the pedal.
2. Keep the BlackBox **switched OFF**. It needs some battery charge.
3. Plug the USB-C cable (with the 3 wires) into the BlackBox. The RP2040-Zero stays plugged into the PC, LED **blue**.
4. Double-click **`2_RESTAURAR_V23.bat`** and press a key.
5. When the program asks (*"LIGUE a chave de energia da BlackBox agora"*), **switch the BlackBox ON**. The LED blinks **red**, then turns **yellow**, **white** and **green**.
6. The program makes the backup (LED **cyan**), compares it with V23 and shows how many sectors will be written.
7. Type **`SIM`** ("yes") and press Enter to confirm.
8. Writing takes about 1 minute (LED **blinking purple**). **Do not unplug anything.**
9. At the end you see **`CONCLUIDO!`** ("done") and the LED **blinks green**. The BlackBox restarts on V23 by itself.
10. Switch the BlackBox off, unplug the RP2040 cable and power it on normally. M-UPGRADE will see the pedal again and you can update through the official route.

If the LED turns **solid red** right after you switch the BlackBox on, it started its normal firmware (the key missed the right moment). **Switch the BlackBox off**: the RP2040 starts blinking again by itself. Switch it on again. It may take 2 or 3 tries, without unplugging anything or closing the program.

If the program can't enter flashing mode within 5 minutes, it gives up without writing. Switch the BlackBox off and try again.

The full backup is saved in `backups/<date_time>/`. **Keep it and never publish it**: it contains your pedal's MAC and unique data.

To make a backup only, without writing, use **`3_SO_BACKUP.bat`**.

To rewrite **all 153 sectors** of V23, even if the pedal is already on V23, use **`4_REGRAVAR_TUDO_V23.bat`**. It makes the same double backup, asks for `SIM` and verifies everything at the end.

### LED table

![LED table](docs/img/06-leds.svg)

| LED | Meaning | What to do |
|---|---|---|
| 🔵 Blue | RP2040 powered and waiting (or the BlackBox detached) | Run the `.bat` / power on the BlackBox |
| 🔴 **Blinking** red | Sending the key to the BlackBox ROM | Switch the BlackBox on now |
| 🟡 Yellow | The BlackBox accepted the key (ACK) | Wait |
| ⚪ White | The RP2040 took over the BlackBox USB | Wait |
| 🟢 Solid green | Flashing mode (UBOOT) ready | Wait |
| 🩵 Cyan | Reading flash (backup or verify) | Wait |
| 🟣 **Blinking** purple | Writing sectors | **Do not unplug** |
| 🟢 **Blinking** green | **Done!** BlackBox restarted on V23 | You can unplug |
| 🔴 **Solid** red | The BlackBox started its normal firmware, or the RP2040 is waiting for you to switch it off | **Switch the BlackBox off**; when the LED blinks again, switch it on |
| 🔴 **Solid** red while reading/writing | A step failed | Read the message in the terminal |

### Troubleshooting

The program messages are in Portuguese; the key ones are translated below.

| Problem | Fix |
|---|---|
| `Python 3.10 ou mais novo nao encontrado` (Python not found) | Install Python and tick "Add python.exe to PATH". Reopen the `.bat`. |
| `firmware oficial V23 nao encontrado` (V23 .fwsc not found) | Put the V23 `.fwsc` in `firmware_blackbox/`. |
| `SHA-256 ... nao confere` (hash mismatch) | The `.fwsc` is not the original V23. Download it again from the official channels. |
| The RP2040 does not show up (no COM port) | Flash the `.uf2` again (Step 3). Try another cable; some are charge-only. |
| LED keeps blinking red and never turns yellow | Check D+ on GP0 and D− on GP1 (not swapped) and GND. Switch the BlackBox off, wait 5 s and on again. A flat battery can also cause this. |
| COM port busy | Close M-UPGRADE, Thonny, serial monitors and Arduino IDE. |
| `a area de boot ... difere da V23` (boot area differs) | Your BlackBox bootloader is not the V23 one. The program stops for safety. Open an *Issue* with the log from `backups/`. |
| Solid red right after switching the BlackBox on | The pedal started its normal firmware. Switch it off, wait for the LED to blink again and switch it on. |
| Solid red while writing | Don't unplug, run `2_RESTAURAR_V23.bat` again. It resumes from whatever still differs. |

### Repository contents

```
1_TESTAR_RP2040.bat          test (writes nothing)
2_RESTAURAR_V23.bat          full V23 restore
3_SO_BACKUP.bat              1 MiB backup only
4_REGRAVAR_TUDO_V23.bat      rewrites all 153 sectors even if already on V23
firmware_rp2040/             ready-made .uf2 files for the RP2040
firmware_blackbox/           put the official V23 .fwsc here
programa/restaurar_v23.py    main program (backup, compare, write, verify)
programa/fwsc_extract.py     extracts the flash image from the .fwsc
rp2040-firmware-src/         RP2040 firmware source (fm1-transporter + LED)
docs/img/                    illustrations
```

Command line (any OS):

```
python -m pip install pyserial
python programa/restaurar_v23.py selftest     # check the .fwsc
python programa/restaurar_v23.py ports        # find the RP2040
python programa/restaurar_v23.py dump         # backup only
python programa/restaurar_v23.py restore      # backup + restore
python programa/restaurar_v23.py restore --tudo      # rewrite every sector
python programa/restaurar_v23.py restore --fwsc "path/BlackBox v23.fwsc"
```

<details>
<summary>Rebuilding the RP2040 firmware (optional)</summary>

You need pico-sdk 2.x, ARM GCC, CMake and Ninja, plus `wl82loader.bin` from [jl-uboot-tool](https://github.com/kagaimiq/jl-uboot-tool) (`data/loaderblobs/usb/wl82loader.bin`).

```
cd rp2040-firmware-src
git clone https://github.com/sekigon-gonnoc/Pico-PIO-USB lib/Pico-PIO-USB   # if the folder is empty
cmake -B build -G Ninja -DPICO_BOARD=waveshare_rp2040_zero -DFM1T_LOADER_BIN=/path/wl82loader.bin
cmake --build build
```

The LED is only enabled with `PICO_BOARD=waveshare_rp2040_zero`.
</details>

<details>
<summary>Technical details</summary>

- SoC: JieLi **AC791N / WL82** (chip ID `0x07910040`, chip key `0x980F`), 1 MiB flash (JEDEC `EB6014`).
- ROM entry: USB key `0x16EF` sent on D+ (clock) / D− (data), followed by SOF-like pulses until the PIO-USB host takes over.
- V23 flash map: `0x00000–0x05FFF` boot + isd_config · `0x06000–0x9EFFF` application · `0x9F000–0xBDFFF` VM · `0xBE000` BTIF · `0xBF000–0xFEFFF` USR · `0xFF000` key_mac.
- The RP2040 firmware refuses writes outside `0x6000–0x9F000`.
- The `.fwsc` is a JieLi UFW container with a marker byte every 0x30 bytes in the first 20 blocks. The header and file list use the ENC cipher (rolling CRC16 key `0xFFFF`). The `flash.bin` inside it (651,264 B, SHA-256 `74f29900…0dfd`) is the image that gets written.
</details>

### Safety: what the tool never does

- Never writes without a full backup first, read twice and identical.
- Never writes if the `.fwsc` is not exactly the original V23 (SHA-256).
- Never writes if your pedal's bootloader differs from V23's.
- Never touches the bootloader (`0x00000–0x05FFF`) or user data/MAC (`0x9F000–0xFFFFF`). The RP2040 firmware blocks that too.
- Asks for confirmation (`SIM`) before writing and verifies every sector afterwards.

### Credits and licenses

- **[FM-1-transporter](https://github.com/kurogedelic/FM-1-transporter)** © 2026 kurogedelic, MIT: base of the RP2040 firmware (source in `rp2040-firmware-src/`, original license kept). This repository adds the status LED, a short (20 ms) wait after false key ACKs, and an automatic re-key when the pedal boots its normal firmware and is switched off.
- **[jl-uboot-tool](https://github.com/kagaimiq/jl-uboot-tool)** by kagaimiq: `wl82loader.bin` (JieLi flash loader) is embedded in the prebuilt `.uf2` files, and some routines were ported from it.
- **[Pico-PIO-USB](https://github.com/sekigon-gonnoc/Pico-PIO-USB)** by sekigon-gonnoc, MIT.
- JieLi UFW/ENC format documented by the community (kagaimiq, jl-misctools).
- This repository's scripts (`programa/`, `.bat`): **GPL-3.0** (see `LICENSE`).
- M-VAVE, BlackBox and JieLi are trademarks of their owners. The BlackBox firmware belongs to M-VAVE and is not distributed here.
