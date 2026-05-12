#!/usr/bin/env python3
"""Minimal Qwen voice cloning smoke test.

Usage examples:
  source venv/bin/activate
  python scripts/qwen_voice_clone_smoketest.py create --audio /tmp/me.mp3 --name steve
  python scripts/qwen_voice_clone_smoketest.py synth --audio /tmp/me.mp3 --text '你好，主人。' --output /tmp/clone.wav
  python scripts/qwen_voice_clone_smoketest.py list
  python scripts/qwen_voice_clone_smoketest.py delete --voice yourVoiceId
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.tts_tool import (
    DEFAULT_QWEN_TTS_BASE_URL,
    DEFAULT_QWEN_TTS_VOICE,
    DEFAULT_QWEN_VC_MODEL,
    _generate_qwen_tts,
    qwen_create_voice_clone,
    qwen_delete_voice_clone,
    qwen_list_voice_clones,
)


def build_tts_config(args: argparse.Namespace) -> dict:
    qwen_cfg = {
        "base_url": args.base_url,
        "model": args.model,
        "voice": args.fallback_voice,
    }
    return {"qwen": qwen_cfg}


def action_create(args: argparse.Namespace) -> dict:
    config = build_tts_config(args)
    return qwen_create_voice_clone(
        reference_audio_path=args.audio,
        tts_config=config,
        preferred_name=args.name,
        target_model=args.model,
        audio_mime_type=args.audio_mime_type,
    )


def action_list(args: argparse.Namespace) -> dict:
    config = build_tts_config(args)
    return qwen_list_voice_clones(
        tts_config=config,
        page_size=args.page_size,
        page_index=args.page_index,
    )


def action_delete(args: argparse.Namespace) -> dict:
    config = build_tts_config(args)
    return qwen_delete_voice_clone(args.voice, tts_config=config)


def action_synth(args: argparse.Namespace) -> dict:
    config = build_tts_config(args)
    created = qwen_create_voice_clone(
        reference_audio_path=args.audio,
        tts_config=config,
        preferred_name=args.name,
        target_model=args.model,
        audio_mime_type=args.audio_mime_type,
    )
    synth_config = {
        "qwen": {
            "base_url": args.base_url,
            "model": args.model,
            "voice": args.fallback_voice,
            "voice_clone": {
                "enabled": True,
                "voice": created["voice"],
                "target_model": created["target_model"],
                "fallback_voice": args.fallback_voice,
            },
        }
    }
    output = str(Path(args.output).expanduser())
    _generate_qwen_tts(args.text, output, synth_config)
    return {
        "voice": created["voice"],
        "target_model": created["target_model"],
        "output_path": output,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Minimal Qwen voice cloning smoke test")
    parser.add_argument("--base-url", default=DEFAULT_QWEN_TTS_BASE_URL)
    parser.add_argument("--model", default=DEFAULT_QWEN_VC_MODEL)
    parser.add_argument("--fallback-voice", default=DEFAULT_QWEN_TTS_VOICE)

    subparsers = parser.add_subparsers(dest="action", required=True)

    create = subparsers.add_parser("create", help="Create a cloned voice from local audio")
    create.add_argument("--audio", required=True, help="Reference audio path (10-20s recommended)")
    create.add_argument("--name", default="custom_voice", help="Preferred voice name")
    create.add_argument("--audio-mime-type", default=None, help="Override MIME type, e.g. audio/mpeg")
    create.set_defaults(func=action_create)

    synth = subparsers.add_parser("synth", help="Create a clone then synthesize one test sentence")
    synth.add_argument("--audio", required=True, help="Reference audio path (10-20s recommended)")
    synth.add_argument("--name", default="custom_voice", help="Preferred voice name")
    synth.add_argument("--audio-mime-type", default=None, help="Override MIME type, e.g. audio/mpeg")
    synth.add_argument("--text", required=True, help="Text to synthesize with cloned voice")
    synth.add_argument("--output", default="/tmp/qwen_voice_clone_smoketest.wav")
    synth.set_defaults(func=action_synth)

    list_cmd = subparsers.add_parser("list", help="List created voice clones")
    list_cmd.add_argument("--page-size", type=int, default=10)
    list_cmd.add_argument("--page-index", type=int, default=0)
    list_cmd.set_defaults(func=action_list)

    delete = subparsers.add_parser("delete", help="Delete a created voice clone")
    delete.add_argument("--voice", required=True, help="Voice ID returned by create/list")
    delete.set_defaults(func=action_delete)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    result = args.func(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
