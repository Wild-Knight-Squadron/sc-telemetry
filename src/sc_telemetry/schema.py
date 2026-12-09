"""Extract telemetry FileDescriptorProtos from the user's own StarCitizen.exe.

Adapted from voidput/sc-telemetry (https://github.com/voidput/sc-telemetry),
MIT License. Copyright (c) 2026 voidput / sc-telemetry contributors.

Nothing extracted here is committed to this repository. The live client does
not need this module: it decodes frames with :mod:`sc_telemetry.wire`. Use
``sc-telemetry extract-schema`` when you want a local ``.proto`` / ``.desc``
copy that matches the installed build (for grpcurl, or to inspect a patch).
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
from typing import Any

from .exceptions import SchemaNotFound
from .paths import find_exe, find_sc_dir, find_wine_prefix

__all__ = ["cache_dir", "extract", "extract_to", "render_proto"]

MARKER = "sc/game/telemetry/v1/api.proto"
PREFIX = "sc/game/telemetry/"

# Wire types valid on google.protobuf.FileDescriptorProto (Google's descriptor
# schema, not CIG's telemetry messages).
_FDP_FIELDS = {
    1: 2,
    2: 2,
    3: 2,
    4: 2,
    5: 2,
    6: 2,
    7: 2,
    8: 2,
    9: 2,
    10: 0,
    11: 0,
    12: 2,
    14: 0,
    15: 2,
}


def cache_dir() -> pathlib.Path:
    if os.name == "nt":
        base = pathlib.Path(os.environ.get("LOCALAPPDATA") or pathlib.Path.home())
        return base / "sc-telemetry"
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = pathlib.Path(xdg) if xdg else pathlib.Path.home() / ".cache"
    return base / "sc-telemetry"


def _varint(buf: bytes, i: int) -> tuple[int, int]:
    result = shift = 0
    while True:
        if i >= len(buf):
            raise ValueError("truncated varint")
        b = buf[i]
        i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7
        if shift > 63:
            raise ValueError("varint too long")


def _walk_fdp(buf: bytes, start: int) -> int:
    """Walk wire fields that are valid for FileDescriptorProto; return end offset."""
    i = start
    last = start
    while i < len(buf):
        try:
            tag, j = _varint(buf, i)
            field, wt = tag >> 3, tag & 7
            if field not in _FDP_FIELDS or _FDP_FIELDS[field] != wt:
                break
            if wt == 0:
                _, j = _varint(buf, j)
            else:
                length, j = _varint(buf, j)
                if j + length > len(buf):
                    break
                j += length
            i = last = j
        except ValueError:
            break
    return last


def extract(exe: str | os.PathLike[str], prefix: str = PREFIX) -> dict[str, Any]:
    """Return ``{proto_name: FileDescriptorProto}`` found in ``exe``.

    Requires the ``protobuf`` package (pulled in by ``sc-telemetry[grpc]``).
    """
    try:
        from google.protobuf import descriptor_pb2
    except ImportError as exc:
        raise ImportError(
            'Schema extraction requires protobuf: pip install "sc-telemetry[grpc]"'
        ) from exc

    needle = prefix.encode()
    seen: dict[str, Any] = {}
    path = pathlib.Path(exe)
    with path.open("rb") as fh:
        import mmap

        size = path.stat().st_size
        if size == 0:
            raise SchemaNotFound(f"empty executable {exe}")
        with mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as blob:
            i = 0
            while True:
                i = blob.find(needle, i)
                if i < 0:
                    break
                for back in (2, 3):
                    start = i - back
                    if start < 0 or blob[start] != 0x0A:
                        continue
                    try:
                        length, name_at = _varint(blob, start + 1)
                    except ValueError:
                        continue
                    if name_at != i:
                        continue
                    end = _walk_fdp(blob, start)
                    fd = descriptor_pb2.FileDescriptorProto()
                    try:
                        fd.ParseFromString(blob[start:end])
                    except Exception:
                        continue
                    if fd.name.startswith(prefix) and (
                        fd.message_type or fd.service or fd.enum_type
                    ):
                        encoded = fd.SerializeToString()
                        prev = seen.get(fd.name)
                        if prev is None or len(encoded) > len(prev.SerializeToString()):
                            seen[fd.name] = fd
                i += 1
    if MARKER not in seen and not seen:
        raise SchemaNotFound(f"no telemetry schema found in {exe}")
    if MARKER not in seen:
        raise SchemaNotFound(
            f"found {sorted(seen)} in {exe} but not {MARKER} "
            "(this build may not include GameTelemetryService)"
        )
    return seen


_LABEL = {1: "optional ", 2: "required ", 3: "repeated "}
_TYPES = {
    1: "double",
    2: "float",
    3: "int64",
    4: "uint64",
    5: "int32",
    6: "fixed64",
    7: "fixed32",
    8: "bool",
    9: "string",
    12: "bytes",
    13: "uint32",
    15: "sfixed32",
    16: "sfixed64",
    17: "sint32",
    18: "sint64",
}


def _ftype(field, pkg: str) -> str:
    if field.type in (11, 14):
        name = field.type_name
        return name[len(pkg) + 2 :] if name.startswith("." + pkg + ".") else name
    return _TYPES[field.type]


def _emit_enum(enum, indent: str) -> list[str]:
    lines = [f"{indent}enum {enum.name} {{"]
    for value in enum.value:
        lines.append(f"{indent}  {value.name} = {value.number};")
    lines.append(f"{indent}}}")
    return lines


def _emit_msg(msg, pkg: str, indent: str, syntax: str) -> list[str]:
    lines = [f"{indent}message {msg.name} {{"]
    maps = {n.name: n for n in msg.nested_type if n.options.map_entry}
    for enum in msg.enum_type:
        lines += _emit_enum(enum, indent + "  ")
    for nested in msg.nested_type:
        if not nested.options.map_entry:
            lines += _emit_msg(nested, pkg, indent + "  ", syntax)
    oneofs: dict[int, list] = {}
    for field in msg.field:
        if field.HasField("oneof_index") and not field.proto3_optional:
            oneofs.setdefault(field.oneof_index, []).append(field)
    done: set[int] = set()
    for field in msg.field:
        if field.HasField("oneof_index") and not field.proto3_optional:
            idx = field.oneof_index
            if idx in done:
                continue
            done.add(idx)
            lines.append(f"{indent}  oneof {msg.oneof_decl[idx].name} {{")
            for member in oneofs[idx]:
                lines.append(f"{indent}    {_ftype(member, pkg)} {member.name} = {member.number};")
            lines.append(f"{indent}  }}")
            continue
        type_name = _ftype(field, pkg)
        short = type_name.rsplit(".", 1)[-1]
        if field.label == 3 and short in maps:
            entry = maps[short]
            key_t = _ftype(entry.field[0], pkg)
            val_t = _ftype(entry.field[1], pkg)
            lines.append(f"{indent}  map<{key_t}, {val_t}> {field.name} = {field.number};")
            continue
        if field.proto3_optional:
            label = "optional "
        elif field.label == 3:
            label = "repeated "
        else:
            label = "" if syntax == "proto3" else _LABEL[field.label]
        lines.append(f"{indent}  {label}{type_name} {field.name} = {field.number};")
    lines.append(f"{indent}}}")
    return lines


def _type_name(name: str, pkg: str) -> str:
    return name[len(pkg) + 2 :] if name.startswith("." + pkg + ".") else name


def render_proto(fd) -> str:
    """Render a FileDescriptorProto as ``.proto`` text."""
    syntax = fd.syntax or "proto2"
    lines = [f'syntax = "{syntax}";', "", f"package {fd.package};", ""]
    lines += [f'import "{dep}";' for dep in fd.dependency]
    if fd.dependency:
        lines.append("")
    for enum in fd.enum_type:
        lines += _emit_enum(enum, "") + [""]
    for msg in fd.message_type:
        lines += _emit_msg(msg, fd.package, "", syntax) + [""]
    for service in fd.service:
        lines.append(f"service {service.name} {{")
        for method in service.method:
            client = "stream " if method.client_streaming else ""
            server = "stream " if method.server_streaming else ""
            inn = _type_name(method.input_type, fd.package)
            out = _type_name(method.output_type, fd.package)
            lines.append(f"  rpc {method.name}({client}{inn}) returns ({server}{out});")
        lines.append("}")
    return "\n".join(lines) + "\n"


def extract_to(
    exe: str | os.PathLike[str],
    outdir: str | os.PathLike[str],
    *,
    prefix: str = PREFIX,
) -> dict[str, Any]:
    """Write extracted ``.proto`` files, raw ``.pb`` descriptors and a ``.desc`` set."""
    from google.protobuf import descriptor_pb2

    seen = extract(exe, prefix=prefix)
    out = pathlib.Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    fds = descriptor_pb2.FileDescriptorSet()
    for name, fd in seen.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(render_proto(fd), encoding="utf-8", newline="\n")
        path.with_suffix(".pb").write_bytes(fd.SerializeToString())
        fds.file.add().CopyFrom(fd)
    (out / "telemetry.desc").write_bytes(fds.SerializeToString())
    source = {
        "exe": str(pathlib.Path(exe)),
        "files": sorted(seen),
        "key": _exe_key(pathlib.Path(exe)),
    }
    (out / "SOURCE.json").write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    return seen


def _exe_key(exe: pathlib.Path) -> str:
    st = exe.stat()
    raw = f"{exe.resolve()}|{st.st_size}|{st.st_mtime_ns}".encode()
    return "exe-" + hashlib.sha1(raw).hexdigest()[:12]


def resolve_exe(
    explicit: str | os.PathLike[str] | None = None,
    sc_dir=None,
    channel: str | None = None,
    prefix: str | os.PathLike[str] | None = None,
):
    if explicit:
        return pathlib.Path(explicit).expanduser()
    env_exe = os.environ.get("SC_TELEMETRY_EXE") or os.environ.get("SCTELEMETRY_EXE")
    if env_exe:
        return pathlib.Path(env_exe).expanduser()
    wine = find_wine_prefix(prefix)
    install = sc_dir if isinstance(sc_dir, pathlib.Path) else find_sc_dir(sc_dir, prefix=wine)
    return find_exe(install, channel, prefix=wine)
