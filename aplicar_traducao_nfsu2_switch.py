#!/usr/bin/env python3
"""
Portador de tradução PT-BR para Need for Speed: Underground 2 (Xbox -> Switch / nfsu2x).

Aplica a tradução oficial de texto PT-BR (MixMods / TraduMix, arquivo LANGUAGES/English.bin
da versão de PC) diretamente dentro da pasta NFSUNDER do port nfsu2x no Switch (ou Xbox):
  - Atualiza apenas LANGUAGES\\ENGLISH.BIN dentro de ZZDATA2.BIN e ZZDATA5.BIN (append seguro)
  - Atualiza os offsets, tamanhos e checksums (CRC EA) em ZDIR.BIN
  - Faz backup automático (.enbak) antes de alterar qualquer arquivo
  - Mantém os outros 8 arquivos ZZDATA*.BIN 100% intocados
  - Suporta --revert para voltar ao inglês original em segundos

Sem dependências externas: funciona apenas com Python 3.8+.
Não contém arquivos do jogo, chaves ou conteúdo protegido.
"""

import argparse
import os
import re
import shutil
import struct
import sys

ENGLISH_HASH = 0x27771A63
LARGEST_HASH = 0x7A27E513  # usado apenas como fallback; limite real lido do próprio ZDIR quando disponível
ORIG_ENGLISH_MAX_FALLBACK = 314360  # tamanho de LARGEST.BIN na versão USA Xbox

# Tabela CRC-32 big-endian utilizada pela EA Black Box em ZDIR.BIN (Ekey/NFS.BIN.Tool)
CRC_TABLE = [
    0x00000000, 0x04C11DB7, 0x09823B6E, 0x0D4326D9, 0x130476DC, 0x17C56B6B, 0x1A864DB2, 0x1E475005,
    0x2608EDB8, 0x22C9F00F, 0x2F8AD6D6, 0x2B4BCB61, 0x350C9B64, 0x31CD86D3, 0x3C8EA00A, 0x384FBDBD,
    0x4C11DB70, 0x48D0C6C7, 0x4593E01E, 0x4152FDA9, 0x5F15ADAC, 0x5BD4B01B, 0x569796C2, 0x52568B75,
    0x6A1936C8, 0x6ED82B7F, 0x639B0DA6, 0x675A1011, 0x791D4014, 0x7DDC5DA3, 0x709F7B7A, 0x745E66CD,
    0x9823B6E0, 0x9CE2AB57, 0x91A18D8E, 0x95609039, 0x8B27C03C, 0x8FE6DD8B, 0x82A5FB52, 0x8664E6E5,
    0xBE2B5B58, 0xBAEA46EF, 0xB7A96036, 0xB3687D81, 0xAD2F2D84, 0xA9EE3033, 0xA4AD16EA, 0xA06C0B5D,
    0xD4326D90, 0xD0F37027, 0xDDB056FE, 0xD9714B49, 0xC7361B4C, 0xC3F706FB, 0xCEB42022, 0xCA753D95,
    0xF23A8028, 0xF6FB9D9F, 0xFBB8BB46, 0xFF79A6F1, 0xE13EF6F4, 0xE5FFEB43, 0xE8BCCD9A, 0xEC7DD02D,
    0x34867077, 0x30476DC0, 0x3D044B19, 0x39C556AE, 0x278206AB, 0x23431B1C, 0x2E003DC5, 0x2AC12072,
    0x128E9DCF, 0x164F8078, 0x1B0CA6A1, 0x1FCDBB16, 0x018AEB13, 0x054BF6A4, 0x0808D07D, 0x0CC9CDCA,
    0x7897AB07, 0x7C56B6B0, 0x71159069, 0x75D48DDE, 0x6B93DDDB, 0x6F52C06C, 0x6211E6B5, 0x66D0FB02,
    0x5E9F46BF, 0x5A5E5B08, 0x571D7DD1, 0x53DC6066, 0x4D9B3063, 0x495A2DD4, 0x44190B0D, 0x40D816BA,
    0xACA5C697, 0xA864DB20, 0xA527FDF9, 0xA1E6E04E, 0xBFA1B04B, 0xBB60ADFC, 0xB6238B25, 0xB2E29692,
    0x8AAD2B2F, 0x8E6C3698, 0x832F1041, 0x87EE0DF6, 0x99A95DF3, 0x9D684044, 0x902B669D, 0x94EA7B2A,
    0xE0B41DE7, 0xE4750050, 0xE9362689, 0xEDF73B3E, 0xF3B06B3B, 0xF771768C, 0xFA325055, 0xFEF34DE2,
    0xC6BCF05F, 0xC27DEDE8, 0xCF3ECB31, 0xCBFFD686, 0xD5B88683, 0xD1799B34, 0xDC3ABDED, 0xD8FBA05A,
    0x690CE0EE, 0x6DCDFD59, 0x608EDB80, 0x644FC637, 0x7A089632, 0x7EC98B85, 0x738AAD5C, 0x774BB0EB,
    0x4F040D56, 0x4BC510E1, 0x46863638, 0x42472B8F, 0x5C007B8A, 0x58C1663D, 0x558240E4, 0x51435D53,
    0x251D3B9E, 0x21DC2629, 0x2C9F00F0, 0x285E1D47, 0x36194D42, 0x32D850F5, 0x3F9B762C, 0x3B5A6B9B,
    0x0315D626, 0x07D4CB91, 0x0A97ED48, 0x0E56F0FF, 0x1011A0FA, 0x14D0BD4D, 0x19939B94, 0x1D528623,
    0xF12F560E, 0xF5EE4BB9, 0xF8AD6D60, 0xFC6C70D7, 0xE22B20D2, 0xE6EA3D65, 0xEBA91BBC, 0xEF68060B,
    0xD727BBB6, 0xD3E6A601, 0xDEA580D8, 0xDA649D6F, 0xC423CD6A, 0xC0E2D0DD, 0xCDA1F604, 0xC960EBB3,
    0xBD3E8D7E, 0xB9FF90C9, 0xB4BCB610, 0xB07DABA7, 0xAE3AFBA2, 0xAAFBE615, 0xA7B8C0CC, 0xA379DD7B,
    0x9B3660C6, 0x9FF77D71, 0x92B45BA8, 0x9675461F, 0x8832161A, 0x8CF30BAD, 0x81B02D74, 0x857130C3,
    0x5D8A9099, 0x594B8D2E, 0x5408ABF7, 0x50C9B640, 0x4E8EE645, 0x4A4FFBF2, 0x470CDD2B, 0x43CDC09C,
    0x7B827D21, 0x7F436096, 0x7200464F, 0x76C15BF8, 0x68860BFD, 0x6C47164A, 0x61043093, 0x65C52D24,
    0x119B4BE9, 0x155A565E, 0x18197087, 0x1CD86D30, 0x029F3D35, 0x065E2082, 0x0B1D065B, 0x0FDC1BEC,
    0x3793A651, 0x3352BBE6, 0x3E119D3F, 0x3AD08088, 0x2497D08D, 0x2056CD3A, 0x2D15EBE3, 0x29D4F654,
    0xC5A92679, 0xC1683BCE, 0xCC2B1D17, 0xC8EA00A0, 0xD6AD50A5, 0xD26C4D12, 0xDF2F6BCB, 0xDBEE767C,
    0xE3A1CBC1, 0xE760D676, 0xEA23F0AF, 0xEEE2ED18, 0xF0A5BD1D, 0xF464A0AA, 0xF9278673, 0xFDE69BC4,
    0x89B8FD09, 0x8D79E0BE, 0x803AC667, 0x84FBDBD0, 0x9ABC8BD5, 0x9E7D9662, 0x933EB0BB, 0x97FFAD0C,
    0xAFB010B1, 0xAB710D06, 0xA6322BDF, 0xA2F33668, 0xBCB4666D, 0xB8757BDA, 0xB5365D03, 0xB1F740B4,
]

FALLBACK_ACCENTS = bytes.maketrans(
    bytes([0xC2, 0xC3, 0xCA, 0xD4, 0xD5, 0xE3, 0xF5]),  # Â Ã Ê Ô Õ ã õ
    b"AAEOOao",
)

STRICT_PRINTF_RE = re.compile(rb"(?<!%)%(?:[+\-0#]*\d*(?:\.\d+)?[diuoxXfFeEgGcsp])")


def ea_data_hash(buf: bytes) -> int:
    h = 0xFFFFFFFF
    for b in buf:
        h = (CRC_TABLE[(b ^ (h >> 24)) & 0xFF] ^ (h << 8)) & 0xFFFFFFFF
    sz = len(buf)
    while True:
        h = (CRC_TABLE[(sz ^ (h >> 24)) & 0xFF] ^ (h << 8)) & 0xFFFFFFFF
        sz >>= 8
        if sz == 0:
            break
    return (~h) & 0xFFFFFFFF


def parse_lang_bin(raw: bytes):
    cid, c0_sz = struct.unpack_from("<II", raw, 0)
    if cid != 0x00039000:
        raise ValueError(f"Chunk inicial inesperado: 0x{cid:08X} (esperado 0x00039000)")
    c0 = raw[8 : 8 + c0_sz]
    unk0, count, tbl_off, str_off = struct.unpack_from("<IIII", c0, 0)
    prefix = c0[0x10:tbl_off]
    order = []
    strings = {}
    for i in range(count):
        h, soff = struct.unpack_from("<II", c0, tbl_off + i * 8)
        end = c0.index(b"\x00", str_off + soff)
        order.append(h)
        strings[h] = c0[str_off + soff : end]

    # Localiza o início do primeiro bloco 0x00030201 após o chunk 0x00039000
    pos = 8 + c0_sz
    tail = b""
    while pos + 8 <= len(raw):
        tcid, tsz = struct.unpack_from("<II", raw, pos)
        if tcid == 0x00030201:
            tail = raw[pos:]
            break
        if tcid == 0:
            pos += 8 + tsz
        else:
            tail = raw[pos:]
            break
    return unk0, tbl_off, prefix, order, strings, tail


def build_xbox_lang_bin(xbox_raw: bytes, pc_raw: bytes, strip_rare_accents: bool = False):
    unk0, tbl_off, x_prefix, x_order, x_map, x_tail = parse_lang_bin(xbox_raw)
    _, _, _, _, p_map, _ = parse_lang_bin(pc_raw)

    if not x_tail:
        raise ValueError("Não encontrei os blocos finais 0x00030201 no ENGLISH.BIN do Xbox.")

    # Corrige typo conhecido da tradução MixMods (0x2FE05D6D: '$s' -> '%s')
    if 0x2FE05D6D in p_map and b"$s" in p_map[0x2FE05D6D]:
        p_map[0x2FE05D6D] = p_map[0x2FE05D6D].replace(b"$s", b"%s")
        print("[fix] Corrigido placeholder '$s' -> '%s' na string 0x2FE05D6D")

    merged = []
    translated = 0
    for h in x_order:
        orig_s = x_map[h]
        if h in p_map:
            new_s = p_map[h]
            if strip_rare_accents:
                new_s = new_s.translate(FALLBACK_ACCENTS)
            o_fmt = sorted(STRICT_PRINTF_RE.findall(orig_s.replace(b"%%", b"")))
            n_fmt = sorted(STRICT_PRINTF_RE.findall(new_s.replace(b"%%", b"")))
            if o_fmt != n_fmt:
                print(f"[aviso] Placeholder diferente em 0x{h:08X} ({o_fmt} != {n_fmt}); mantendo original EN.")
                new_s = orig_s
            else:
                translated += 1
        else:
            new_s = orig_s
        merged.append((h, new_s))

    new_tbl = bytearray()
    new_strs = bytearray()
    for h, s in merged:
        new_tbl += struct.pack("<II", h, len(new_strs))
        new_strs += s + b"\x00"

    body = struct.pack("<IIII", unk0, len(merged), tbl_off, tbl_off + len(new_tbl)) + x_prefix + new_tbl + new_strs
    while len(body) % 4 != 0:
        body += b"\x00"

    new_c0 = struct.pack("<II", 0x00039000, len(body)) + body
    rem = len(new_c0) % 128
    if rem != 0:
        pad_total = 128 - rem
        if pad_total < 8:
            pad_total += 128
        pad_chunk = struct.pack("<II", 0, pad_total - 8) + b"\x00" * (pad_total - 8)
    else:
        pad_chunk = b""

    out = new_c0 + pad_chunk + x_tail
    return out, translated, len(merged)


def read_zdir(path: str):
    raw = open(path, "rb").read()
    if len(raw) % 24 != 0:
        raise ValueError(f"ZDIR.BIN inválido: tamanho {len(raw)} não é múltiplo de 24")
    return [list(struct.unpack_from("<6I", raw, i)) for i in range(0, len(raw), 24)]


def revert_backups(game_dir: str):
    for fn in ("ZDIR.BIN", "ZZDATA2.BIN", "ZZDATA5.BIN"):
        bak = os.path.join(game_dir, os.path.splitext(fn)[0] + ".enbak")
        dst = os.path.join(game_dir, fn)
        if not os.path.isfile(bak):
            raise FileNotFoundError(f"Backup não encontrado: {bak}")
        shutil.copyfile(bak, dst)
        print(f"[revert] Restaurado {fn} a partir de {os.path.basename(bak)}")
    print("Concluído: arquivos restaurados para o inglês original.")


def main():
    ap = argparse.ArgumentParser(
        description="Aplica a tradução PT-BR (MixMods/TraduMix) na pasta NFSUNDER do nfsu2x (Switch/Xbox)."
    )
    ap.add_argument("--game", required=True, help="Caminho para a pasta NFSUNDER (onde estão ZDIR.BIN e ZZDATA*.BIN)")
    ap.add_argument("--pc-english", help="Caminho para o English.bin PT-BR da MixMods/TraduMix")
    ap.add_argument("--out", help="Opcional: grava os 3 arquivos gerados nesta pasta sem alterar --game")
    ap.add_argument(
        "--strip-rare-accents",
        action="store_true",
        help="Remove acentos de Â Ã Ê Ô Õ ã õ (use apenas se aparecer quadrado/letra faltando na fonte do Switch)",
    )
    ap.add_argument("--revert", action="store_true", help="Restaura ZDIR.BIN, ZZDATA2.BIN e ZZDATA5.BIN dos backups .enbak")
    args = ap.parse_args()

    game_dir = os.path.abspath(args.game)
    if args.revert:
        revert_backups(game_dir)
        return 0

    if not args.pc_english:
        ap.error("--pc-english é obrigatório (use --revert para restaurar backup).")

    zdir_path = os.path.join(game_dir, "ZDIR.BIN")
    if not os.path.isfile(zdir_path):
        raise FileNotFoundError(f"ZDIR.BIN não encontrado em: {game_dir}")

    entries = read_zdir(zdir_path)
    eng_entries = [e for e in entries if e[0] == ENGLISH_HASH]
    if not eng_entries:
        raise RuntimeError("Nenhuma entrada LANGUAGES\\ENGLISH.BIN (hash 0x27771A63) encontrada em ZDIR.BIN.")

    # Descobre em quais arquivos ZZDATA está ENGLISH.BIN (na versão USA: 2 e 5)
    target_arcs = sorted({e[1] for e in eng_entries})
    print(f"[info] Entradas ENGLISH.BIN encontradas nos arquivos ZZDATA: {target_arcs}")

    # Lê e valida o ENGLISH.BIN original do primeiro arquivo encontrado
    first = eng_entries[0]
    first_arc_path = os.path.join(game_dir, f"ZZDATA{first[1]}.BIN")
    with open(first_arc_path, "rb") as f:
        f.seek(first[2] * 2048)
        xbox_en_raw = f.read(first[4])

    orig_chk = ea_data_hash(xbox_en_raw)
    if orig_chk != first[5]:
        raise RuntimeError(
            f"Checksum do ENGLISH.BIN atual não bate com ZDIR.BIN (0x{orig_chk:08X} != 0x{first[5]:08X}). "
            "Use uma pasta NFSUNDER original USA."
        )
    print(f"[ok] ENGLISH.BIN original validado (len={len(xbox_en_raw)}, crc=0x{orig_chk:08X})")

    pc_raw = open(args.pc_english, "rb").read()
    new_eng, translated, total = build_xbox_lang_bin(xbox_en_raw, pc_raw, strip_rare_accents=args.strip_rare_accents)
    new_sz = len(new_eng)
    new_chk = ea_data_hash(new_eng)

    if new_sz > ORIG_ENGLISH_MAX_FALLBACK:
        raise RuntimeError(
            f"ENGLISH.BIN PT-BR ({new_sz} bytes) excedeu o tamanho seguro de LARGEST.BIN ({ORIG_ENGLISH_MAX_FALLBACK} bytes)."
        )

    aligned_sz = (new_sz + 2047) & ~2047
    new_eng_padded = new_eng + b"\x00" * (aligned_sz - new_sz)
    print(f"[ok] PT-BR gerado: {translated}/{total} strings traduzidas, {new_sz} bytes (crc=0x{new_chk:08X})")

    dst_dir = os.path.abspath(args.out) if args.out else game_dir
    os.makedirs(dst_dir, exist_ok=True)

    # Faz backup automático (.enbak) se estiver gravando diretamente em --game
    if dst_dir == game_dir:
        for fn in ["ZDIR.BIN"] + [f"ZZDATA{a}.BIN" for a in target_arcs]:
            bak = os.path.join(game_dir, os.path.splitext(fn)[0] + ".enbak")
            if not os.path.exists(bak):
                shutil.copyfile(os.path.join(game_dir, fn), bak)
                print(f"[backup] {fn} -> {os.path.basename(bak)}")

    # Aplica append alinhado a 2048 bytes apenas nos ZZDATA alvo
    new_local = {}
    for arc in target_arcs:
        src_arc = os.path.join(game_dir, f"ZZDATA{arc}.BIN")
        dst_arc = os.path.join(dst_dir, f"ZZDATA{arc}.BIN")
        orig_sz = os.path.getsize(src_arc)
        if orig_sz % 2048 != 0:
            raise RuntimeError(f"ZZDATA{arc}.BIN não está alinhado a 2048 bytes ({orig_sz}).")
        new_local[arc] = orig_sz // 2048
        if dst_arc != src_arc:
            shutil.copyfile(src_arc, dst_arc)
        with open(dst_arc, "r+b") as f:
            f.seek(orig_sz)
            f.write(new_eng_padded)
        print(f"[ok] ZZDATA{arc}.BIN atualizado (+{aligned_sz} bytes, setor 0x{new_local[arc]:X})")

    # Recalcula setores globais de todos os ZZDATA presentes
    arc_ids = sorted(
        int(m.group(1))
        for fn in os.listdir(game_dir)
        for m in [re.fullmatch(r"ZZDATA(\d+)\.BIN", fn, re.IGNORECASE)]
        if m
    )
    base_sec = {}
    cum_sec = 0
    for arc in arc_ids:
        base_sec[arc] = cum_sec
        p = os.path.join(dst_dir, f"ZZDATA{arc}.BIN") if arc in target_arcs else os.path.join(game_dir, f"ZZDATA{arc}.BIN")
        cum_sec += os.path.getsize(p) // 2048

    # Atualiza ZDIR.BIN
    zdir_new = bytearray()
    upd = 0
    for h, arc, lsec, gsec, fsz, chk in entries:
        if h == ENGLISH_HASH and arc in target_arcs:
            lsec = new_local[arc]
            fsz = new_sz
            chk = new_chk
            upd += 1
        gsec = base_sec[arc] + lsec
        zdir_new += struct.pack("<6I", h, arc, lsec, gsec, fsz, chk)

    dst_zdir = os.path.join(dst_dir, "ZDIR.BIN")
    with open(dst_zdir, "wb") as f:
        f.write(zdir_new)

    # Verifica leitura de volta
    for h, arc, lsec, gsec, fsz, chk in read_zdir(dst_zdir):
        assert gsec == base_sec[arc] + lsec, "Erro no setor global!"
        if h == ENGLISH_HASH and arc in target_arcs:
            with open(os.path.join(dst_dir, f"ZZDATA{arc}.BIN"), "rb") as f:
                f.seek(lsec * 2048)
                got = f.read(fsz)
            if got != new_eng or ea_data_hash(got) != chk:
                raise RuntimeError(f"Falha na verificação final de ZZDATA{arc}.BIN!")

    print(f"[pronto] ZDIR.BIN ({upd} entradas) e ZZDATA{target_arcs} gravados e verificados em: {dst_dir}")
    if args.out:
        print("Copie ZDIR.BIN e os ZZDATA atualizados para /switch/nfsu2x/game/NFSUNDER/ no cartão SD.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
