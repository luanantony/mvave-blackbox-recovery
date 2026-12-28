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
2. [Qual .bat usar](#qual-bat-usar)
3. [Como funciona](#como-funciona)
4. [Material necessário](#material-necessário)
5. [Passo 1: Preparar o cabo USB-C](#passo-1-preparar-o-cabo-usb-c)
6. [Passo 2: Soldar os fios na RP2040-Zero](#passo-2-soldar-os-fios-na-rp2040-zero)
7. [Passo 3: Gravar o arquivo .uf2 na RP2040-Zero](#passo-3-gravar-o-arquivo-uf2-na-rp2040-zero)
8. [Passo 4: Baixar o firmware oficial V23](#passo-4-baixar-o-firmware-oficial-v23)
9. [Passo 5: Instalar o Python](#passo-5-instalar-o-python)
10. [Passo 6: Testar](#passo-6-testar)
11. [Passo 7: Restaurar a BlackBox](#passo-7-restaurar-a-blackbox)
12. [Passo 8: Reparar o bootloader, só se precisar](#passo-8-reparar-o-bootloader-só-se-precisar)
13. [Passo 9: Forçar a V23 sem backup, último recurso](#passo-9-forçar-a-v23-sem-backup-último-recurso)
14. [Tabela dos LEDs](#tabela-dos-leds)
15. [Problemas comuns](#problemas-comuns)
16. [O que tem neste repositório](#o-que-tem-neste-repositório)
17. [Segurança: o que o programa nunca faz](#segurança-o-que-o-programa-nunca-faz)
18. [Créditos e licenças](#créditos-e-licenças)

### Quando usar

Use este método se a sua BlackBox:

- só aparece no Windows como **"PD40 BOOT Recovery"** (USB `VID_3654 PID_7940`) e some depois de uns 2 segundos;
- não liga mais depois de uma atualização ou de um firmware modificado;
- mostra no **M-UPGRADE** a mensagem *"Firmware format does not match the device upgrade protocol"* quando você tenta gravar um `.fwsc`.

O modo PD40 só aceita pacotes `.mrec`, que a M-VAVE não publica. Este método passa por cima disso: entra no **bootloader da ROM do chip** (JieLi AC791N / WL82), que não pode ser apagado, e regrava a pedaleira com a V23 original.

### Qual .bat usar

**Comece sempre pelo `2_RESTAURAR_V23.bat`.** Ele resolve a maioria dos casos. Só passe para outro se acontecer uma destas situações:

- **O `2` parou e mandou usar o `5`** (*"so o fim do bootloader (0x4000-0x5FFF) foi alterado"*): use o **`5_REPARAR_BOOTLOADER.bat`**.
- **O `2` ou o `5` parou dizendo que o início do bootloader também difere** (*"abaixo de 0x4000"*): use o **`6_FORCAR_V23_SEM_BACKUP.bat`**.
- **Terminou com `CONCLUIDO!`, mas a BlackBox não liga ou funciona mal**: use o **`6_FORCAR_V23_SEM_BACKUP.bat`**, que também apaga as configurações.

| Arquivo | Quando usar | O que ele faz | Faz backup? | `.uf2` na RP2040 |
|---|---|---|---|---|
| **`1_TESTAR_RP2040.bat`** | Antes de tudo, para conferir se está tudo pronto. | Confere o `.fwsc` e procura a RP2040. Não grava nada. | Não precisa | qualquer um |
| **`2_RESTAURAR_V23.bat`** | **Caso normal.** A pedaleira não liga, está presa no PD40 ou está com firmware errado. | Grava só os setores do aplicativo que estão diferentes da V23. | Sim | normal |
| **`3_SO_BACKUP.bat`** | Você quer só uma cópia da memória, sem mudar nada. | Lê 1 MiB duas vezes e salva. Não grava nada. | É só isso | qualquer um |
| **`4_REGRAVAR_TUDO_V23.bat`** | A pedaleira já está na V23, mas você quer instalar de novo. | Grava os 153 setores do aplicativo, mesmo os que já estão iguais. | Sim | normal |
| **`5_REPARAR_BOOTLOADER.bat`** | O `2` parou e mandou usar este. | Conserta o fim do bootloader e o aplicativo. Mantém as configurações. | Sim | **reparo** |
| **`6_FORCAR_V23_SEM_BACKUP.bat`** | **Último recurso**, nos casos da lista acima. | Grava a V23 inteira e **apaga as configurações**. | **NÃO. Não dá para desfazer** | **forçar** |

Os nomes *normal*, *reparo* e *forçar* são os três arquivos `.uf2` explicados no [Passo 3](#passo-3-gravar-o-arquivo-uf2-na-rp2040-zero). Se a RP2040 estiver com o arquivo errado, o programa avisa qual é o certo e para sem gravar nada.

**Quando o `6` não ajuda:**

- O programa não acha a RP2040 ou a BlackBox, as duas leituras do backup saem diferentes ou dá erro ao gravar. Isso costuma ser fio, solda, cabo ou bateria. Veja [Problemas comuns](#problemas-comuns).
- Sumiram os amps, as caixas (IR) ou os presets de fábrica. Eles não vêm no `.fwsc` da M-VAVE, então nenhum destes programas consegue trazê-los de volta. Eles também não são apagados por nenhum `.bat` daqui.

**O que já foi testado:** o `2`, o `4` e o `5` já funcionaram em BlackBox de verdade. O `6` só foi testado em simulação até agora. Se você usar, conte o resultado em uma *Issue*.

### Como funciona

1. A RP2040-Zero fica entre o PC e a BlackBox, ligada só nos pinos de dados do USB (D+, D−) e no GND.
2. Quando você liga a BlackBox, a RP2040 envia nos fios de dados a "chave" que faz a ROM do chip abrir o modo de gravação (**UBOOT**).
3. A RP2040 vira o "host USB" da BlackBox e carrega o loader de flash da JieLi.
4. O programa no PC faz **backup completo** (1 MiB, lido duas vezes e comparado), compara com a V23 oficial e grava **só os setores diferentes**, conferindo cada um.
5. Tudo é lido de novo e verificado. A BlackBox reinicia já na V23.

No uso normal, só o aplicativo é gravado. O bootloader (`0x00000–0x05FFF`), as configurações, os amps, as caixas e os presets (`0x9F000–0xFFFFF`) **não são tocados**. Só os arquivos `5` e `6` gravam no bootloader, e só o `6` apaga as configurações.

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
6. O drive fecha sozinho e o LED da placa acende **azul**. Pronto, a RP2040 está preparada.

Você só repete este passo se precisar usar o `.bat` `5` ou `6`, ou se quiser voltar para o arquivo normal. Não precisa apagar nada antes: o arquivo novo substitui o antigo.

Qual arquivo usar:

| Tipo | Para quais `.bat` | RP2040-Zero (com LED) | Outra RP2040, como a Pico (sem LED) |
|---|---|---|---|
| **Normal** (comece por este) | `2` e `4` | `blackbox-v23-transporter-led.uf2` | `blackbox-v23-transporter-sem-led.uf2` |
| **Reparo** | `5` | `blackbox-v23-reparo-boot-led.uf2` | `blackbox-v23-reparo-boot-sem-led.uf2` |
| **Forçar** | `6` | `blackbox-v23-forcar-led.uf2` | `blackbox-v23-forcar-sem-led.uf2` |

O `1` e o `3` funcionam com qualquer um deles. Os pinos são sempre os mesmos: GP0, GP1 e GND.

São arquivos separados por segurança: cada um só deixa gravar a parte da memória que o seu `.bat` precisa. O normal bloqueia o bootloader.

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

Use o `.uf2` **normal** na RP2040.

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

O backup completo fica em `backups/<data_hora>/`. **Guarde e não publique esses arquivos**: eles têm os dados e as configurações da sua pedaleira.

Para só fazer o backup, sem gravar nada, use **`3_SO_BACKUP.bat`**.

Para regravar **todos os 153 setores** da V23, mesmo que a pedaleira já esteja na V23, use **`4_REGRAVAR_TUDO_V23.bat`**. Ele faz o mesmo backup duplo, pede `SIM` e verifica tudo no fim.

### Passo 8: Reparar o bootloader, só se precisar

Faça este passo **só se o `2_RESTAURAR_V23.bat` parar com uma mensagem como esta**:

```
AVISO: a area de boot [0x00000, 0x06000) difere da V23 em ... byte(s) (primeiro em 0x004000).
Os primeiros 16 KiB estao corretos; so o fim do bootloader (0x4000-0x5FFF) foi alterado.
Interrompido: nada foi gravado. Use o 5_REPARAR_BOOTLOADER.bat (veja o README).
```

Isso quer dizer que parte do bootloader foi sobrescrita. Pode acontecer quando um firmware feito para as versões até a 020, que começam em `0x4000`, é gravado em uma BlackBox na V23, que começa em `0x6000`.

1. **Guarde uma cópia da pasta `backups`** em outro lugar.
2. Deixe a BlackBox **DESLIGADA**, com bateria. Não mexa nos 3 fios.
3. Troque o firmware da RP2040: desconecte-a do PC, segure **BOOT**, conecte de novo, solte e copie **`firmware_rp2040/blackbox-v23-reparo-boot-led.uf2`** para o drive **RPI-RP2**. O LED fica **azul**.
4. Dê dois cliques em **`5_REPARAR_BOOTLOADER.bat`** e aperte uma tecla.
5. Quando o programa pedir, **LIGUE a BlackBox**.
6. Espere o backup terminar, digite **`SIM`** e aperte Enter.
7. **Não desligue nem desconecte nada** até aparecer **`CONCLUIDO!`**.
8. Desligue a BlackBox, tire o cabo da RP2040 e ligue de novo normalmente.

Se der erro durante a gravação, rode o `5_REPARAR_BOOTLOADER.bat` de novo. O modo de gravação fica na ROM do chip e não depende do bootloader que está sendo consertado.

Se o programa disser que *"o bootloader ja esta igual ao da V23"*, você não precisa deste passo: volte para o `.uf2` normal e use o `2_RESTAURAR_V23.bat`.

### Passo 9: Forçar a V23 sem backup, último recurso

> [!CAUTION]
> Este modo **apaga o firmware e as configurações da pedaleira sem salvar backup. Não dá para desfazer.** Antes, rode o `3_SO_BACKUP.bat` se quiser guardar uma cópia.

Use só nos casos indicados em [Qual .bat usar](#qual-bat-usar).

1. Deixe a BlackBox **DESLIGADA**, com bateria.
2. Troque o firmware da RP2040, como no Passo 8, mas copie **`firmware_rp2040/blackbox-v23-forcar-led.uf2`**.
3. Dê dois cliques em **`6_FORCAR_V23_SEM_BACKUP.bat`** e aperte uma tecla.
4. Quando o programa pedir, **LIGUE a BlackBox**.
5. Leia o aviso, digite **`APAGAR`** e aperte Enter. `SIM` não funciona aqui, de propósito.
6. **Não desligue nem desconecte nada** até aparecer **`CONCLUIDO!`**. Se der erro no meio, rode o mesmo `.bat` de novo.
7. Desligue a BlackBox, tire o cabo da RP2040 e ligue de novo. A V23 recria as configurações de fábrica sozinha.

Os amps, as caixas e os presets de fábrica são mantidos, porque não vêm no `.fwsc`.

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
| `a area de boot ... difere da V23` | O bootloader da sua BlackBox foi alterado. Se o primeiro endereço for `0x004000` ou maior, siga o [Passo 8](#passo-8-reparar-o-bootloader-só-se-precisar). Se for menor, veja o [Passo 9](#passo-9-forçar-a-v23-sem-backup-último-recurso). |
| `janela do firmware na RP2040-Zero eh ...` | A RP2040 está com o `.uf2` de outro `.bat`. A mensagem diz qual arquivo gravar (Passo 3). |
| `dump1 e dump2 diferem` | As duas leituras saíram diferentes, então nada foi gravado. Confira as soldas, o GND e a bateria, e tente de novo. |
| Vermelho fixo logo depois de ligar a BlackBox | A pedaleira iniciou o firmware normal. Desligue a BlackBox, espere o LED voltar a piscar e ligue de novo. |
| Vermelho fixo durante a gravação | Não desligue nada, rode o mesmo `.bat` de novo. Ele recomeça a partir do que estiver diferente. |

### O que tem neste repositório

```
1_TESTAR_RP2040.bat          teste (não grava nada)
2_RESTAURAR_V23.bat          restauração completa da V23
3_SO_BACKUP.bat              só backup de 1 MiB
4_REGRAVAR_TUDO_V23.bat      regrava os 153 setores mesmo se já estiver na V23
5_REPARAR_BOOTLOADER.bat     conserta o fim do bootloader e grava a V23
6_FORCAR_V23_SEM_BACKUP.bat  último recurso: grava tudo e apaga as configurações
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
python programa/restaurar_v23.py reparar-boot        # conserta o fim do bootloader (.uf2 de reparo)
python programa/restaurar_v23.py forcar              # grava tudo SEM backup (.uf2 de forçar)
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

Para os outros dois tipos, acrescente `-DFM1T_BOOT_REPAIR=ON` (reparo) ou `-DFM1T_FORCE=ON` (forçar).
</details>

<details>
<summary>Detalhes técnicos</summary>

- SoC: JieLi **AC791N / WL82** (chip ID `0x07910040`, chip key `0x980F`), flash de 1 MiB (JEDEC `EB6014` ou `856014`).
- Entrada na ROM: chave USB `0x16EF` enviada em D+ (clock) / D− (dados), seguida de pulsos tipo SOF até o host PIO-USB assumir.
- Mapa da flash V23: `0x00000–0x05FFF` boot + isd_config · `0x06000–0x9EFFF` aplicativo · `0x9F000–0xBDFFF` VM · `0xBE000` BTIF · `0xBF000–0xFEFFF` USR (amps, caixas e presets, que não vêm no `.fwsc`) · `0xFF000` key_mac.
- Faixa que cada `.uf2` deixa gravar: normal `0x06000–0x9EFFF` · reparo `0x04000–0x9EFFF` · forçar `0x00000–0xB1FFF`. O resto é recusado pela própria RP2040.
- Nas versões até a 020, o aplicativo começa em `0x4000`; na 022 e na 023, em `0x6000`.
- O `.fwsc` é um container UFW da JieLi com um byte marcador a cada 0x30 bytes nos 20 primeiros blocos. Cabeçalho e lista de arquivos usam a cifra ENC (chave CRC16 rolante `0xFFFF`). O `flash.bin` de dentro dele (651 264 B, SHA-256 `74f29900…0dfd`) é a imagem gravada.
</details>

### Segurança: o que o programa nunca faz

Todos os modos:

- Nunca gravam se o `.fwsc` não for exatamente a V23 original (SHA-256).
- Nunca tocam nos amps, caixas e presets (`0xBF000–0xFEFFF`) nem nos dados do aparelho (`0xBE000` e `0xFF000`). O firmware da RP2040 também bloqueia isso.
- Pedem confirmação antes de gravar, conferem cada setor e releem toda a memória no fim.

Os modos `2`, `4` e `5`:

- Nunca gravam sem antes ter um backup completo, lido duas vezes e idêntico.
- Nunca tocam nas configurações.
- O `2` e o `4` nunca tocam no bootloader. O `5` só grava o fim dele (`0x4000–0x5FFF`) e só se os primeiros 16 KB forem iguais aos da V23.

O modo `6` é a exceção: não faz backup, pode regravar o bootloader inteiro e apaga as configurações. Por isso ele tem um `.uf2` próprio e pede para digitar `APAGAR`.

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
2. [Which .bat to use](#which-bat-to-use)
3. [How it works](#how-it-works)
4. [What you need](#what-you-need)
5. [Step 1: Prepare the USB-C cable](#step-1-prepare-the-usb-c-cable)
6. [Step 2: Solder the wires to the RP2040-Zero](#step-2-solder-the-wires-to-the-rp2040-zero)
7. [Step 3: Flash the .uf2 file to the RP2040-Zero](#step-3-flash-the-uf2-file-to-the-rp2040-zero)
8. [Step 4: Download the official V23 firmware](#step-4-download-the-official-v23-firmware)
9. [Step 5: Install Python](#step-5-install-python)
10. [Step 6: Test](#step-6-test)
11. [Step 7: Restore the BlackBox](#step-7-restore-the-blackbox)
12. [Step 8: Repair the bootloader, only if needed](#step-8-repair-the-bootloader-only-if-needed)
13. [Step 9: Force V23 without a backup, last resort](#step-9-force-v23-without-a-backup-last-resort)
14. [LED table](#led-table)
15. [Troubleshooting](#troubleshooting)
16. [Repository contents](#repository-contents)
17. [Safety: what the tool never does](#safety-what-the-tool-never-does)
18. [Credits and licenses](#credits-and-licenses)

### When to use it

Use this if your BlackBox:

- only shows up in Windows as **"PD40 BOOT Recovery"** (USB `VID_3654 PID_7940`) and disappears after about 2 seconds;
- no longer boots after an update or a modified firmware;
- makes **M-UPGRADE** say *"Firmware format does not match the device upgrade protocol"* when you try to flash a `.fwsc`.

PD40 mode only accepts `.mrec` packages, which M-VAVE does not publish. This method goes around it: it enters the chip's **mask-ROM bootloader** (JieLi AC791N / WL82), which cannot be erased, and rewrites the pedal with the original V23.

### Which .bat to use

**Always start with `2_RESTAURAR_V23.bat`.** It fixes most cases. Only move on to another one in these situations:

- **`2` stopped and told you to use `5`** (*"so o fim do bootloader (0x4000-0x5FFF) foi alterado"*, only the end of the bootloader was changed): use **`5_REPARAR_BOOTLOADER.bat`**.
- **`2` or `5` stopped saying the start of the bootloader differs too** (*"abaixo de 0x4000"*, below 0x4000): use **`6_FORCAR_V23_SEM_BACKUP.bat`**.
- **It finished with `CONCLUIDO!` but the BlackBox does not boot or misbehaves**: use **`6_FORCAR_V23_SEM_BACKUP.bat`**, which also erases the settings.

| File | When to use it | What it does | Backup? | `.uf2` on the RP2040 |
|---|---|---|---|---|
| **`1_TESTAR_RP2040.bat`** (test) | Before anything else, to check that everything is ready. | Checks the `.fwsc` and looks for the RP2040. Writes nothing. | Not needed | any |
| **`2_RESTAURAR_V23.bat`** (restore) | **The normal case.** The pedal does not boot, is stuck in PD40 or runs the wrong firmware. | Writes only the application sectors that differ from V23. | Yes | normal |
| **`3_SO_BACKUP.bat`** (backup only) | You only want a copy of the memory, without changing anything. | Reads 1 MiB twice and saves it. Writes nothing. | That's all it does | any |
| **`4_REGRAVAR_TUDO_V23.bat`** (rewrite all) | The pedal is already on V23 but you want to install it again. | Writes all 153 application sectors, even identical ones. | Yes | normal |
| **`5_REPARAR_BOOTLOADER.bat`** (repair) | `2` stopped and told you to use this one. | Repairs the end of the bootloader and the application. Keeps the settings. | Yes | **repair** |
| **`6_FORCAR_V23_SEM_BACKUP.bat`** (force) | **Last resort**, in the cases listed above. | Writes the whole V23 and **erases the settings**. | **NO. It cannot be undone** | **force** |

*Normal*, *repair* and *force* are the three `.uf2` files explained in [Step 3](#step-3-flash-the-uf2-file-to-the-rp2040-zero). If the RP2040 has the wrong one, the program tells you which one to use and stops without writing anything.

**When `6` does not help:**

- The program can't find the RP2040 or the BlackBox, the two backup reads differ, or writing fails. That is usually a wire, solder joint, cable or battery problem. See [Troubleshooting](#troubleshooting).
- The factory amps, cabs (IRs) or presets are gone. They are not part of M-VAVE's `.fwsc`, so none of these programs can bring them back. No `.bat` here erases them either.

**What has been tested:** `2`, `4` and `5` have worked on real BlackBox pedals. `6` has only been tested in simulation so far. If you use it, please report the result in an *Issue*.

### How it works

1. The RP2040-Zero sits between the PC and the BlackBox, connected only to the USB data lines (D+, D−) and GND.
2. When you power the BlackBox on, the RP2040 sends the "key" on the data lines that makes the chip's ROM open its flashing mode (**UBOOT**).
3. The RP2040 becomes the BlackBox's USB host and loads JieLi's flash loader.
4. The PC program makes a **full backup** (1 MiB, read twice and compared), compares it with the official V23 and writes **only the sectors that differ**, verifying each one.
5. Everything is read back and verified. The BlackBox restarts on V23.

In normal use only the application is written. The bootloader (`0x00000–0x05FFF`), settings, amps, cabs and presets (`0x9F000–0xFFFFF`) are **not touched**. Only files `5` and `6` write to the bootloader, and only `6` erases the settings.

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
6. The drive closes by itself and the board LED turns **blue**. The RP2040 is ready.

You only repeat this step if you need `.bat` `5` or `6`, or to go back to the normal file. There is nothing to erase first: the new file replaces the old one.

Which file to use:

| Type | For which `.bat` | RP2040-Zero (with LED) | Other RP2040, such as the Pico (no LED) |
|---|---|---|---|
| **Normal** (start with this one) | `2` and `4` | `blackbox-v23-transporter-led.uf2` | `blackbox-v23-transporter-sem-led.uf2` |
| **Repair** | `5` | `blackbox-v23-reparo-boot-led.uf2` | `blackbox-v23-reparo-boot-sem-led.uf2` |
| **Force** | `6` | `blackbox-v23-forcar-led.uf2` | `blackbox-v23-forcar-sem-led.uf2` |

`1` and `3` work with any of them. The pins are always the same: GP0, GP1 and GND.

They are separate files for safety: each one only allows writing to the part of the memory its `.bat` needs. The normal one blocks the bootloader.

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

Use the **normal** `.uf2` on the RP2040.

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

The full backup is saved in `backups/<date_time>/`. **Keep it and never publish it**: it contains your pedal's data and settings.

To make a backup only, without writing, use **`3_SO_BACKUP.bat`**.

To rewrite **all 153 sectors** of V23, even if the pedal is already on V23, use **`4_REGRAVAR_TUDO_V23.bat`**. It makes the same double backup, asks for `SIM` and verifies everything at the end.

### Step 8: Repair the bootloader, only if needed

Do this **only if `2_RESTAURAR_V23.bat` stops with a message like this**:

```
AVISO: a area de boot [0x00000, 0x06000) difere da V23 em ... byte(s) (primeiro em 0x004000).
Os primeiros 16 KiB estao corretos; so o fim do bootloader (0x4000-0x5FFF) foi alterado.
Interrompido: nada foi gravado. Use o 5_REPARAR_BOOTLOADER.bat (veja o README).
```

It means part of the bootloader was overwritten. This can happen when firmware made for versions up to 020, which start at `0x4000`, is written to a BlackBox on V23, which starts at `0x6000`.

1. **Keep a copy of the `backups` folder** somewhere else.
2. Keep the BlackBox **switched OFF**, with some battery charge. Leave the 3 wires as they are.
3. Change the RP2040 firmware: unplug it from the PC, hold **BOOT**, plug it back in, release, and copy **`firmware_rp2040/blackbox-v23-reparo-boot-led.uf2`** to the **RPI-RP2** drive. The LED turns **blue**.
4. Double-click **`5_REPARAR_BOOTLOADER.bat`** and press a key.
5. When the program asks, **switch the BlackBox ON**.
6. Wait for the backup to finish, type **`SIM`** ("yes") and press Enter.
7. **Do not switch off or unplug anything** until you see **`CONCLUIDO!`** ("done").
8. Switch the BlackBox off, unplug the RP2040 cable and power it on normally.

If writing fails halfway, run `5_REPARAR_BOOTLOADER.bat` again. Flashing mode lives in the chip's ROM and does not depend on the bootloader being repaired.

If the program says *"o bootloader ja esta igual ao da V23"* (the bootloader already matches V23), you don't need this step: go back to the normal `.uf2` and use `2_RESTAURAR_V23.bat`.

### Step 9: Force V23 without a backup, last resort

> [!CAUTION]
> This mode **erases the pedal's firmware and settings without saving a backup. It cannot be undone.** Run `3_SO_BACKUP.bat` first if you want to keep a copy.

Use it only in the cases listed in [Which .bat to use](#which-bat-to-use).

1. Keep the BlackBox **switched OFF**, with some battery charge.
2. Change the RP2040 firmware as in Step 8, but copy **`firmware_rp2040/blackbox-v23-forcar-led.uf2`**.
3. Double-click **`6_FORCAR_V23_SEM_BACKUP.bat`** and press a key.
4. When the program asks, **switch the BlackBox ON**.
5. Read the warning, type **`APAGAR`** ("erase") and press Enter. `SIM` does not work here, on purpose.
6. **Do not switch off or unplug anything** until you see **`CONCLUIDO!`**. If it fails halfway, run the same `.bat` again.
7. Switch the BlackBox off, unplug the RP2040 cable and power it on. V23 recreates its default settings by itself.

The factory amps, cabs and presets are kept, because they are not part of the `.fwsc`.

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
| `a area de boot ... difere da V23` (boot area differs) | Your BlackBox bootloader was changed. If the first address is `0x004000` or higher, follow [Step 8](#step-8-repair-the-bootloader-only-if-needed). If it is lower, see [Step 9](#step-9-force-v23-without-a-backup-last-resort). |
| `janela do firmware na RP2040-Zero eh ...` (wrong RP2040 firmware) | The RP2040 has the `.uf2` for another `.bat`. The message says which file to flash (Step 3). |
| `dump1 e dump2 diferem` (the two reads differ) | Nothing was written. Check the solder joints, GND and battery, then try again. |
| Solid red right after switching the BlackBox on | The pedal started its normal firmware. Switch it off, wait for the LED to blink again and switch it on. |
| Solid red while writing | Don't unplug, run the same `.bat` again. It resumes from whatever still differs. |

### Repository contents

```
1_TESTAR_RP2040.bat          test (writes nothing)
2_RESTAURAR_V23.bat          full V23 restore
3_SO_BACKUP.bat              1 MiB backup only
4_REGRAVAR_TUDO_V23.bat      rewrites all 153 sectors even if already on V23
5_REPARAR_BOOTLOADER.bat     repairs the end of the bootloader and writes V23
6_FORCAR_V23_SEM_BACKUP.bat  last resort: writes everything and erases the settings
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
python programa/restaurar_v23.py reparar-boot        # repair the end of the bootloader (repair .uf2)
python programa/restaurar_v23.py forcar              # write everything, NO backup (force .uf2)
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

For the other two types, add `-DFM1T_BOOT_REPAIR=ON` (repair) or `-DFM1T_FORCE=ON` (force).
</details>

<details>
<summary>Technical details</summary>

- SoC: JieLi **AC791N / WL82** (chip ID `0x07910040`, chip key `0x980F`), 1 MiB flash (JEDEC `EB6014` or `856014`).
- ROM entry: USB key `0x16EF` sent on D+ (clock) / D− (data), followed by SOF-like pulses until the PIO-USB host takes over.
- V23 flash map: `0x00000–0x05FFF` boot + isd_config · `0x06000–0x9EFFF` application · `0x9F000–0xBDFFF` VM · `0xBE000` BTIF · `0xBF000–0xFEFFF` USR (amps, cabs and presets, not part of the `.fwsc`) · `0xFF000` key_mac.
- Range each `.uf2` allows writing to: normal `0x06000–0x9EFFF` · repair `0x04000–0x9EFFF` · force `0x00000–0xB1FFF`. The RP2040 itself refuses everything else.
- In versions up to 020 the application starts at `0x4000`; in 022 and 023, at `0x6000`.
- The `.fwsc` is a JieLi UFW container with a marker byte every 0x30 bytes in the first 20 blocks. The header and file list use the ENC cipher (rolling CRC16 key `0xFFFF`). The `flash.bin` inside it (651,264 B, SHA-256 `74f29900…0dfd`) is the image that gets written.
</details>

### Safety: what the tool never does

All modes:

- Never write if the `.fwsc` is not exactly the original V23 (SHA-256).
- Never touch the amps, cabs and presets (`0xBF000–0xFEFFF`) or the device data (`0xBE000` and `0xFF000`). The RP2040 firmware blocks that too.
- Ask for confirmation before writing, verify every sector and read the whole memory back at the end.

Modes `2`, `4` and `5`:

- Never write without a full backup first, read twice and identical.
- Never touch the settings.
- `2` and `4` never touch the bootloader. `5` only writes the end of it (`0x4000–0x5FFF`), and only if the first 16 KB match V23.

Mode `6` is the exception: it makes no backup, may rewrite the whole bootloader and erases the settings. That is why it has its own `.uf2` and asks you to type `APAGAR`.

### Credits and licenses

- **[FM-1-transporter](https://github.com/kurogedelic/FM-1-transporter)** © 2026 kurogedelic, MIT: base of the RP2040 firmware (source in `rp2040-firmware-src/`, original license kept). This repository adds the status LED, a short (20 ms) wait after false key ACKs, and an automatic re-key when the pedal boots its normal firmware and is switched off.
- **[jl-uboot-tool](https://github.com/kagaimiq/jl-uboot-tool)** by kagaimiq: `wl82loader.bin` (JieLi flash loader) is embedded in the prebuilt `.uf2` files, and some routines were ported from it.
- **[Pico-PIO-USB](https://github.com/sekigon-gonnoc/Pico-PIO-USB)** by sekigon-gonnoc, MIT.
- JieLi UFW/ENC format documented by the community (kagaimiq, jl-misctools).
- This repository's scripts (`programa/`, `.bat`): **GPL-3.0** (see `LICENSE`).
- M-VAVE, BlackBox and JieLi are trademarks of their owners. The BlackBox firmware belongs to M-VAVE and is not distributed here.
