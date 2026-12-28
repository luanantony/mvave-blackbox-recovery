#!/usr/bin/env python3
"""Backup completo e restauracao segura do firmware original BlackBox V23 via RP2040-Zero.

Full backup and safe restore of the original M-VAVE BlackBox V23 firmware via an RP2040-Zero.
https://github.com/luanantony/mvave-blackbox-recovery  (GPL-3.0)

Modos: restore (padrao), restore --tudo, reparar-boot (fim do bootloader) e forcar (sem backup).
Cada um exige o .uf2 correspondente na RP2040; veja o README.

Fluxo padrao (restore):
  1. Encontra o dongle RP2040-Zero (USB 2E8A:000A, portas console + data).
  2. Aguarda a BlackBox entrar em WL82 UBOOT1.00 (ROM fixa do AC791N).
  3. Valida chip key (980F) e janela de escrita travada no firmware (6000-9F000).
  4. Le a flash inteira (1 MiB) DUAS vezes e exige igualdade byte-a-byte (backup).
  5. Verifica se [0x00000, 0x06000) (uboot/isd_config/PD40 Recovery) ja esta identico
     ao V23 original; se algum byte diferir, interrompe sem gravar.
  6. Compara [0x06000, 0x9F000) contra a imagem extraida do .fwsc oficial e grava SOMENTE os setores de
     4 KiB que diferem (cada setor tem erase + write + read-back verify no RP2040).
  7. Rele os 1 MiB completos e confirma:
       - [0x00000, 0x9F000) == imagem V23 original
       - [0x9F000, 0x100000) == backup original (VM, BTIF, USR e key_mac intactos)
  8. Envia RUN_APP para reiniciar direto no firmware original BlackBox_023.
"""
import argparse
import hashlib
import json
import os
import sys
import threading
import time
import zlib
from pathlib import Path

# pyserial pode estar instalado localmente em programa/_libs (os .bat fazem isso).
sys.path.insert(0, str(Path(__file__).resolve().parent / "_libs"))
try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("ERRO: pyserial nao instalado. Rode: python -m pip install pyserial\n"
             "ERROR: pyserial missing. Run: python -m pip install pyserial")

VID, PID = 0x2E8A, 0x000A
FLASH_SIZE = 0x100000          # 1 MiB
SECTOR = 0x1000
APP_MIN = 0x6000
APP_END = 0x9F000              # flash.bin da V23 = 651,264 B (0x9F000)
EXPECTED_WIN = "6000-9F000"
# Modo "reparar-boot": tambem regrava o fim do bootloader da V23. Um firmware feito para
# as versoes ate a 020 (app em 0x4000) sobrescreve [0x4000, 0x6000) numa V23 (app em 0x6000).
# Exige o firmware .uf2 separado, que anuncia a janela abaixo.
BOOT_FIX_MIN = 0x4000
BOOT_FIX_WIN = "4000-9F000"
EXPECTED_KEY = "980F"

EXPECTED_FWSC_SHA256 = "67b087c9bd2aae98f09d63d70a6ab7fbe54826c4389b0dc874a4f183ab84415c"
EXPECTED_STOCK_SHA256 = "74f299008af90d0dcbf8fc7ab0d9054120ea413e07bedc898e21cf0dcc4e0dfd"

HERE = Path(__file__).resolve().parent          # <repo>/programa
ROOT = HERE.parent                               # <repo>
FW_DIR = ROOT / "firmware_blackbox"
UF2_NAME = "firmware_rp2040/blackbox-v23-transporter-led.uf2"
UF2_BOOT_NAME = "firmware_rp2040/blackbox-v23-reparo-boot-led.uf2"
# Modo "forcar": grava a V23 inteira (bootloader e app) e apaga as configuracoes, sem backup.
# A V23 recria [0x9F000, 0xB2000) quando encontra essa area vazia (visto numa pedaleira real).
# [0xBF000, 0xFF000) guarda os amps, caixas e presets de fabrica, que NAO vem no .fwsc:
# apagar sem backup seria uma perda definitiva, por isso fica de fora.
FORCE_END = 0xB2000
FORCE_WIN = "0-B2000"
UF2_FORCE_NAME = "firmware_rp2040/blackbox-v23-forcar-led.uf2"

sys.path.insert(0, str(HERE))
from fwsc_extract import extract_flash  # noqa: E402


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def find_fwsc(explicit: str | None) -> Path:
    """Acha o .fwsc oficial da V23: o informado em --fwsc ou qualquer .fwsc em firmware_blackbox/
    cujo SHA-256 seja o da V23 original."""
    if explicit:
        p = Path(explicit)
        if not p.is_file():
            sys.exit(f"ERRO: arquivo nao encontrado: {p}")
        return p
    candidates = sorted(FW_DIR.glob("*.fwsc"))
    for p in candidates:
        if sha256_bytes(p.read_bytes()) == EXPECTED_FWSC_SHA256:
            return p
    found = "\n".join(f"  - {p.name}" for p in candidates) or "  (nenhum .fwsc)"
    sys.exit(
        "ERRO: firmware oficial V23 nao encontrado em firmware_blackbox/.\n"
        "Baixe o 'BlackBox v23' (.fwsc) da M-VAVE e coloque nessa pasta.\n"
        f"Arquivos encontrados:\n{found}\n"
        f"SHA-256 esperado: {EXPECTED_FWSC_SHA256}\n"
        "ERROR: official V23 .fwsc not found in firmware_blackbox/ (see README)."
    )


def load_verified_stock(fwsc_arg: str | None) -> bytes:
    fwsc_path = find_fwsc(fwsc_arg)
    raw = fwsc_path.read_bytes()
    fwsc_sha = sha256_bytes(raw)
    if fwsc_sha != EXPECTED_FWSC_SHA256:
        sys.exit(
            f"ERRO: SHA-256 de {fwsc_path.name} nao confere com a V23 original!\n"
            f"  obtido:   {fwsc_sha}\n"
            f"  esperado: {EXPECTED_FWSC_SHA256}"
        )
    try:
        product, stock = extract_flash(raw)
    except ValueError as e:
        sys.exit(f"ERRO ao extrair {fwsc_path.name}: {e}")
    if len(stock) != APP_END:
        sys.exit(f"ERRO: flash.bin com tamanho invalido: {len(stock)} B (esperado {APP_END} B)")
    got_sha = sha256_bytes(stock)
    if got_sha != EXPECTED_STOCK_SHA256:
        sys.exit(
            f"ERRO: SHA-256 da imagem extraida nao confere!\n"
            f"  obtido:   {got_sha}\n"
            f"  esperado: {EXPECTED_STOCK_SHA256}"
        )
    print(f"Firmware oficial: {fwsc_path.name} ({product}) -> imagem de {len(stock)} B verificada")
    return stock


def diff_sectors(current: bytes, stock: bytes, start: int = APP_MIN) -> list[int]:
    """Retorna lista de setores de 4 KiB em [start, APP_END) que diferem de stock."""
    out = []
    for addr in range(start, APP_END, SECTOR):
        if current[addr:addr + SECTOR] != stock[addr:addr + SECTOR]:
            out.append(addr)
    return out


class Console(threading.Thread):
    """Drena continuamente a porta de console (CDC 0) para nao travar o handshake."""

    def __init__(self, port: str, log_path: Path):
        super().__init__(daemon=True)
        self.port = port
        self.s = serial.Serial(port, 115200, timeout=0.2)
        self.s.dtr = True
        self.log = open(log_path, "a", encoding="utf-8", errors="replace")
        self.lines: list[str] = []
        self.stop_flag = False

    def _reopen(self) -> None:
        # Queda momentanea da COM: registra e tenta reabrir ate o fim, sem perder o log.
        self.log.write(f"[host {time.strftime('%H:%M:%S')}] console caiu, reabrindo {self.port}\n")
        self.log.flush()
        try:
            self.s.close()
        except Exception:
            pass
        while not self.stop_flag:
            time.sleep(0.5)
            try:
                self.s = serial.Serial(self.port, 115200, timeout=0.2)
                self.s.dtr = True
                self.log.write(f"[host {time.strftime('%H:%M:%S')}] console reaberto\n")
                self.log.flush()
                return
            except Exception:
                continue

    def run(self) -> None:
        buf = b""
        while not self.stop_flag:
            try:
                chunk = self.s.read(4096)
            except Exception:
                if self.stop_flag:
                    break
                self._reopen()
                continue
            if not chunk:
                continue
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                text = line.decode(errors="replace").rstrip()
                self.lines.append(text)
                self.log.write(text + "\n")
                self.log.flush()

    def close(self) -> None:
        self.stop_flag = True
        try:
            self.s.close()
        except Exception:
            pass
        try:
            self.log.close()
        except Exception:
            pass

    def seen(self, needle: str) -> bool:
        return any(needle in line for line in self.lines)


def find_ports(uf2: str = UF2_NAME) -> tuple[str | None, str]:
    ports = sorted(p.device for p in list_ports.comports() if p.vid == VID and p.pid == PID)
    if not ports:
        sys.exit(
            "ERRO: placa RP2040-Zero com firmware de recuperacao (2E8A:000A) nao encontrada.\n"
            f"Verifique se copiou {uf2} para o drive RPI-RP2 e reconectou o USB."
        )
    data = None
    for p in ports:
        try:
            s = serial.Serial(p, 115200, timeout=0.3)
            s.dtr = True
            time.sleep(0.2)
            s.reset_input_buffer()
            s.write(b"ping\n")
            t0, buf = time.time(), b""
            while time.time() - t0 < 1.5:
                buf += s.read(64)
                if b"PONG" in buf:
                    break
            s.close()
            if b"PONG" in buf:
                data = p
                break
        except serial.SerialException:
            continue
    if not data:
        sys.exit(f"ERRO: nenhuma porta entre {ports} respondeu 'PONG' ao comando ping.")
    console = next((p for p in ports if p != data), None)
    return console, data


def open_data(port: str) -> serial.Serial:
    s = serial.Serial(port, 115200, timeout=5)
    s.dtr = True
    time.sleep(0.2)
    s.reset_input_buffer()
    return s


def request(s: serial.Serial, line: str, timeout: float = 30.0) -> str:
    s.reset_input_buffer()
    s.write(line.encode("ascii") + b"\n")
    s.timeout = timeout
    reply = s.readline().decode(errors="replace").strip()
    if not reply:
        sys.exit(f"ERRO: sem resposta para '{line}'")
    return reply


def parse_kv(reply: str) -> dict[str, str]:
    return dict(tok.split("=", 1) for tok in reply.split()[1:] if "=" in tok)


def uboot_ready(s: serial.Serial) -> bool:
    s.reset_input_buffer()
    s.write(b"status\n")
    s.timeout = 1.0
    reply = s.readline().decode(errors="replace").strip()
    if not reply.startswith("OK"):
        return False
    return parse_kv(reply).get("uboot") == "1"


def wait_uboot(s: serial.Serial, console: Console | None, timeout: float) -> serial.Serial:
    print("Aguardando a BlackBox entrar em WL82 UBOOT1.00...")
    print("  1) Confira que 5V/VBUS NAO esta ligado na RP2040-Zero (somente GP0=D+, GP1=D-, GND=GND).")
    print("  2) Com a BlackBox conectada nos 3 fios, LIGUE a chave de energia da BlackBox agora!")
    print("  3) Se o LED ficar VERMELHO FIXO, a BlackBox ligou no firmware normal: DESLIGUE-a,")
    print("     espere o LED voltar a piscar e LIGUE de novo. / Solid red: switch it OFF, then ON again.")
    t0 = time.time()
    port = s.port
    while time.time() - t0 < timeout:
        try:
            if uboot_ready(s):
                print(f"\nUBOOT1.00 conectado em {time.time() - t0:.0f} s!")
                return s
        except serial.SerialException as e:
            # A COM de dados pode cair por um instante na troca chave -> host USB.
            print(f"\n[aviso] porta de dados {port} caiu ({e}); reabrindo...", flush=True)
            try:
                s.close()
            except Exception:
                pass
            while time.time() - t0 < timeout:
                time.sleep(0.5)
                try:
                    s = open_data(port)
                    print(f"[aviso] {port} reaberta", flush=True)
                    break
                except serial.SerialException:
                    continue
            continue
        print(".", end="", flush=True)
        time.sleep(0.5)
    print()
    hint = ""
    if console and console.seen("D- pulled up"):
        hint = "\nDICA: o log detectou pull-up em D- -> seus fios D+ (GP0) e D- (GP1) estao invertidos!"
    elif console and console.seen("ACK"):
        hint = "\nDICA: houve ACK no log. Desligue a BlackBox, rode de novo e ligue a BlackBox quando pedir (pode levar 2-3 tentativas)."
    sys.exit(f"ERRO: BlackBox nao entrou em UBOOT1.00 dentro de {timeout:.0f} s.{hint}")


def read_flash(s: serial.Serial, addr: int, length: int, label: str = "") -> bytes:
    reply = request(s, f"read {addr:#x} {length}", timeout=30.0)
    if not reply.startswith("DATA "):
        sys.exit(f"ERRO em read {addr:#x}+{length}: {reply}")
    n = int(reply.split()[1])
    data = bytearray()
    s.timeout = 15.0
    while len(data) < n:
        chunk = s.read(min(65536, n - len(data)))
        if not chunk:
            sys.exit(f"ERRO: leitura travou em {len(data):#x} de {n:#x}")
        data += chunk
        pct = len(data) * 100 // n
        print(f"\r{label}{pct:3d}%  ({len(data):>7} / {n} B)", end="", flush=True)
    print()
    end = s.readline().decode(errors="replace").strip()
    crc = zlib.crc32(data) & 0xFFFFFFFF
    if end != f"END {crc:08X}":
        sys.exit(f"ERRO: CRC da leitura nao confere ({end}, local {crc:08X})")
    return bytes(data)


def write_sector(s: serial.Serial, addr: int, payload: bytes, min_addr: int = APP_MIN,
                 end_addr: int = APP_END) -> None:
    if len(payload) != SECTOR:
        raise ValueError("setor precisa ter 4096 bytes")
    if addr < min_addr or addr >= end_addr or (addr % SECTOR):
        sys.exit(f"ERRO DE SEGURANCA: tentativa de escrita fora de [{min_addr:#x}, {end_addr:#x}): {addr:#x}")
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    s.reset_input_buffer()
    s.write(f"wsec {addr:#x} {crc:08X}\n".encode("ascii"))
    s.write(payload)
    s.flush()
    s.timeout = 30.0
    reply = s.readline().decode(errors="replace").strip()
    if reply != "OK":
        sys.exit(f"ERRO ao gravar setor {addr:#08x}: {reply!r}")


def cmd_selftest(args: argparse.Namespace) -> int:
    stock = load_verified_stock(args.fwsc)
    fake_same = stock + (b"\xAA" * (FLASH_SIZE - APP_END))
    assert diff_sectors(fake_same, stock) == []
    fake_corrupt = bytearray(fake_same)
    fake_corrupt[0x6000] ^= 0xFF
    fake_corrupt[0x9EFFF] ^= 0x01
    assert diff_sectors(bytes(fake_corrupt), stock) == [0x6000, 0x9E000]
    print("SELFTEST OK:")
    print(f"  imagem V23 (flash.bin): {len(stock)} B, SHA-256={EXPECTED_STOCK_SHA256}")
    print(f"  pacote .fwsc V23: SHA-256={EXPECTED_FWSC_SHA256}")
    print(f"  Janela permitida: {APP_MIN:#x}..{APP_END:#x} ({(APP_END - APP_MIN) // SECTOR} setores de 4 KiB)")
    print("  Areas protegidas (nunca tocadas): 0x00000..0x06000 e 0x9F000..0x100000")
    return 0


def cmd_ports(args: argparse.Namespace) -> int:
    console, data = find_ports()
    print(f"console={console}  data={data}")
    return 0


def run_backup_and_maybe_restore(args: argparse.Namespace, do_restore: bool, fix_boot: bool = False) -> int:
    stock = load_verified_stock(args.fwsc)
    write_min = BOOT_FIX_MIN if fix_boot else APP_MIN
    want_win = BOOT_FIX_WIN if fix_boot else EXPECTED_WIN
    want_uf2 = UF2_BOOT_NAME if fix_boot else UF2_NAME
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_dir = ROOT / "backups" / ts
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "console.log"

    console_port, data_port = find_ports(want_uf2)
    console = Console(console_port, log_path) if console_port else None
    if console:
        console.start()
    print(f"RP2040-Zero conectada: console={console_port}  data={data_port}")
    print(f"Pasta de backup: {out_dir}")

    s = open_data(data_port)
    try:
        if not uboot_ready(s):
            s = wait_uboot(s, console, args.timeout)

        info = request(s, "info", timeout=30.0)
        print(f"Dispositivo: {info}")
        if not info.startswith("OK"):
            sys.exit(f"ERRO no comando info: {info}")
        kv = parse_kv(info)
        if kv.get("key") != EXPECTED_KEY:
            sys.exit(f"ERRO: chip key inesperado ({kv.get('key')}, esperado {EXPECTED_KEY})")
        win = kv.get("win")
        if do_restore and win != want_win:
            sys.exit(
                f"ERRO DE SEGURANCA: janela do firmware na RP2040-Zero eh {win!r} "
                f"(esperado {want_win!r}). Grave na RP2040 o arquivo {want_uf2}."
            )
        print(f"Chip AC791N/WL82 OK | Flash JEDEC ID = {kv.get('id')} | Janela = {win}")

        # 1) Backup completo de 1 MiB (duas leituras identicas)
        print("\n[1/4] Fazendo backup completo de 1 MiB (leitura 1 de 2)...")
        dump1 = read_flash(s, 0, FLASH_SIZE, "  L1: ")
        (out_dir / "dump1.bin").write_bytes(dump1)

        print("[1/4] Fazendo backup completo de 1 MiB (leitura 2 de 2)...")
        dump2 = read_flash(s, 0, FLASH_SIZE, "  L2: ")
        (out_dir / "dump2.bin").write_bytes(dump2)

        same = dump1 == dump2
        manifest = {
            "date": time.strftime("%Y-%m-%d %H:%M:%S"),
            "info": info,
            "length": FLASH_SIZE,
            "dumps_identical": same,
            "sha256_dump1": sha256_bytes(dump1),
            "sha256_dump2": sha256_bytes(dump2),
            "stock_sha256": EXPECTED_STOCK_SHA256,
        }
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        if not same:
            first = next(i for i in range(FLASH_SIZE) if dump1[i] != dump2[i])
            sys.exit(
                f"ERRO: dump1 e dump2 diferem (primeiro byte em {first:#08x})! "
                "Nada foi gravado. Verifique o cabo/conexoes e tente novamente."
            )
        print(f"Backup verificado (dump1 == dump2), SHA-256 = {manifest['sha256_dump1']}")

        # 2) Verificacao da area de boot [0x00000, 0x06000)
        head_diffs = [i for i in range(APP_MIN) if dump1[i] != stock[i]]
        if head_diffs:
            print(
                f"\nAVISO: a area de boot [0x00000, 0x06000) difere da V23 em "
                f"{len(head_diffs)} byte(s) (primeiro em {head_diffs[0]:#08x})."
            )
            if head_diffs[0] < BOOT_FIX_MIN:
                print("O inicio do bootloader (abaixo de 0x4000) tambem difere.")
                if do_restore:
                    sys.exit("Interrompido: nada foi gravado. Guarde a pasta de backup e veja no README "
                             "quando usar o 6_FORCAR_V23_SEM_BACKUP.bat.")
            elif not fix_boot:
                print("Os primeiros 16 KiB estao corretos; so o fim do bootloader (0x4000-0x5FFF) foi alterado.")
                print("Pode acontecer quando um firmware para versoes ate a 020 e gravado numa V23.")
                if do_restore:
                    sys.exit("Interrompido: nada foi gravado. Use o 5_REPARAR_BOOTLOADER.bat (veja o README).")
        elif fix_boot and not getattr(args, "tudo", False):
            print("\nO bootloader ja esta igual ao da V23: nao ha o que reparar nele.")
            sys.exit(f"Nada foi gravado. Grave na RP2040 o {UF2_NAME} e use o 2_RESTAURAR_V23.bat.")

        # 3) Diferencas na area permitida [write_min, 0x9F000)
        sectors = diff_sectors(dump1, stock, write_min)
        print(f"\n[2/4] Setores de 4 KiB diferentes da V23 original em [{write_min:#x}, 0x9F000): {len(sectors)}")
        if do_restore and getattr(args, "tudo", False):
            sectors = list(range(write_min, APP_END, SECTOR))
            print(f"  --tudo: regravando TODOS os {len(sectors)} setores da V23, mesmo os ja identicos.")
        if not sectors:
            print("A flash ja esta 100% identica ao firmware original V23!")
            if do_restore:
                print("Enviando runapp para iniciar a BlackBox...")
                request(s, "runapp", timeout=10.0)
            return 0
        print(f"  Primeiro: {sectors[0]:#08x}  |  Ultimo: {sectors[-1]:#08x}")

        if not do_restore:
            print("\nModo --dry-run (somente backup e analise): nenhum byte foi gravado.")
            return 0

        if not args.yes:
            print("\nPronto para restaurar o firmware ORIGINAL BlackBox V23.")
            print(f"Serao gravados {len(sectors)} setores em [{write_min:#x}, 0x9F000). VM/BTIF/USR/key_mac ficam intactos.")
            if fix_boot:
                print("ATENCAO: isto inclui o fim do bootloader (0x4000-0x5FFF). Os primeiros 16 KiB nao sao tocados.")
            ans = input("Digite SIM e pressione Enter para gravar: ").strip()
            if ans.upper() != "SIM":
                print("Cancelado pelo usuario. Nada foi gravado (backup mantido).")
                return 0

        # 4) Gravacao segura setor-por-setor (cada setor tem erase+write+verify no RP2040)
        print(f"\n[3/4] Gravando {len(sectors)} setores da V23 original (NAO desconecte!)...")
        t0 = time.time()
        for idx, addr in enumerate(sectors, 1):
            write_sector(s, addr, stock[addr:addr + SECTOR], write_min)
            pct = idx * 100 // len(sectors)
            print(f"\r  Gravando: {pct:3d}%  ({idx}/{len(sectors)})  setor {addr:#08x}", end="", flush=True)
        print(f"\n  Gravacao concluida em {time.time() - t0:.1f} s!")

        # 5) Releitura completa de verificacao
        print("\n[4/4] Releitura completa de 1 MiB para verificacao final...")
        after = read_flash(s, 0, FLASH_SIZE, "  V : ")
        (out_dir / "after_restore.bin").write_bytes(after)

        if after[:APP_END] != stock:
            bad = next(i for i in range(APP_END) if after[i] != stock[i])
            sys.exit(f"ERRO CRITICO: divergencia pos-gravacao em {bad:#08x}!")
        if after[APP_END:] != dump1[APP_END:]:
            bad = next(i for i in range(APP_END, FLASH_SIZE) if after[i] != dump1[i])
            sys.exit(f"ERRO CRITICO: area protegida mudou em {bad:#08x}!")

        print("VERIFICACAO 100% OK:")
        print("  [0x00000, 0x9F000) == BlackBox V23 original (byte a byte)")
        print("  [0x9F000, 0x100000) == backup original (VM, BTIF, USR e key_mac 100% preservados)")

        print("\nReiniciando a BlackBox no firmware original V23 (runapp)...")
        print(request(s, "runapp", timeout=10.0))
        print("\nCONCLUIDO! Pode desconectar o cabo da RP2040-Zero e testar a BlackBox normalmente.")
        return 0
    finally:
        s.close()
        if console:
            console.close()


def run_force(args: argparse.Namespace) -> int:
    """Instala a V23 inteira e apaga as configuracoes, sem salvar backup."""
    stock = load_verified_stock(args.fwsc)
    target = stock + b"\xFF" * (FORCE_END - APP_END)
    out_dir = ROOT / "backups" / (time.strftime("%Y%m%d_%H%M%S") + "_forcar")
    out_dir.mkdir(parents=True, exist_ok=True)
    console_port, data_port = find_ports(UF2_FORCE_NAME)
    console = Console(console_port, out_dir / "console.log") if console_port else None
    if console:
        console.start()
    print(f"RP2040-Zero conectada: console={console_port}  data={data_port}")

    s = open_data(data_port)
    try:
        if not uboot_ready(s):
            s = wait_uboot(s, console, args.timeout)
        info = request(s, "info", timeout=30.0)
        print(f"Dispositivo: {info}")
        if not info.startswith("OK"):
            sys.exit(f"ERRO no comando info: {info}")
        kv = parse_kv(info)
        if kv.get("key") != EXPECTED_KEY:
            sys.exit(f"ERRO: chip key inesperado ({kv.get('key')}, esperado {EXPECTED_KEY})")
        if kv.get("win") != FORCE_WIN:
            sys.exit(
                f"ERRO DE SEGURANCA: janela do firmware na RP2040-Zero eh {kv.get('win')!r} "
                f"(esperado {FORCE_WIN!r}). Grave na RP2040 o arquivo {UF2_FORCE_NAME}."
            )

        print("\n[1/3] Lendo as areas que devem ficar intactas (so para conferir no fim, nada e salvo)...")
        boot = read_flash(s, 0, APP_MIN, "  B : ")
        keep = read_flash(s, FORCE_END, FLASH_SIZE - FORCE_END, "  P : ")

        # Bootloader: so os setores que diferem da V23. App e configuracoes: tudo.
        sectors = [a for a in range(0, APP_MIN, SECTOR) if boot[a:a + SECTOR] != stock[a:a + SECTOR]]
        print(f"  Setores do bootloader diferentes da V23: {len(sectors)}")
        sectors += range(APP_MIN, FORCE_END, SECTOR)

        if not args.yes:
            print("\n*** INSTALACAO FORCADA, SEM BACKUP: NAO HA COMO DESFAZER ***")
            print("  Apaga : o firmware atual e todas as configuracoes.")
            print("  Grava : a V23 original completa.")
            print("  Mantem: amps, caixas e presets de fabrica (nao vem no .fwsc) e os dados do aparelho.")
            ans = input("Digite APAGAR e pressione Enter para continuar: ").strip()
            if ans.upper() != "APAGAR":
                print("Cancelado pelo usuario. Nada foi gravado.")
                return 0

        print(f"\n[2/3] Gravando {len(sectors)} setores (NAO desconecte!)...")
        t0 = time.time()
        for idx, addr in enumerate(sectors, 1):
            write_sector(s, addr, target[addr:addr + SECTOR], 0, FORCE_END)
            print(f"\r  Gravando: {idx * 100 // len(sectors):3d}%  ({idx}/{len(sectors)})  setor {addr:#08x}",
                  end="", flush=True)
        print(f"\n  Gravacao concluida em {time.time() - t0:.1f} s!")

        print("\n[3/3] Releitura completa de 1 MiB para verificacao final...")
        after = read_flash(s, 0, FLASH_SIZE, "  V : ")
        if after[:FORCE_END] != target:
            bad = next(i for i in range(FORCE_END) if after[i] != target[i])
            sys.exit(f"ERRO CRITICO: divergencia pos-gravacao em {bad:#08x}! Rode este programa de novo.")
        if after[FORCE_END:] != keep:
            sys.exit("ERRO CRITICO: uma area protegida mudou!")
        print("VERIFICACAO 100% OK:")
        print("  [0x00000, 0x9F000) == BlackBox V23 original (byte a byte)")
        print("  [0x9F000, 0xB2000) == vazio (a V23 recria as configuracoes ao ligar)")
        print("  [0xB2000, 0x100000) == como estava")
        print("\nReiniciando a BlackBox no firmware original V23 (runapp)...")
        print(request(s, "runapp", timeout=10.0))
        print("\nCONCLUIDO! Pode desconectar o cabo da RP2040-Zero e testar a BlackBox normalmente.")
        return 0
    finally:
        s.close()
        if console:
            console.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Backup e restauracao da BlackBox V23 via RP2040-Zero")
    ap.add_argument("cmd", choices=["selftest", "ports", "dump", "restore", "reparar-boot", "forcar"])
    ap.add_argument("--fwsc", default=None, help="Caminho do .fwsc V23 (padrao: procura em firmware_blackbox/)")
    ap.add_argument("--timeout", type=float, default=300.0)
    ap.add_argument("--yes", action="store_true", help="Nao pedir confirmacao interativa")
    ap.add_argument("--tudo", action="store_true",
                    help="Regravar todos os setores permitidos, mesmo se ja estiverem identicos")
    args = ap.parse_args()

    if args.cmd == "selftest":
        return cmd_selftest(args)
    if args.cmd == "ports":
        return cmd_ports(args)
    if args.cmd == "dump":
        return run_backup_and_maybe_restore(args, do_restore=False)
    if args.cmd == "forcar":
        return run_force(args)
    return run_backup_and_maybe_restore(args, do_restore=True, fix_boot=args.cmd == "reparar-boot")


if __name__ == "__main__":
    raise SystemExit(main())
