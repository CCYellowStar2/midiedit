import argparse
from .core import MidiEditor


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="MIDI Editor CLI")
    parser.add_argument("--file", help="Path to the MIDI file")
    parser.add_argument("--gui", action="store_true", help="Open the visual MIDI editor")
    parser.add_argument("--list", action="store_true", help="List tracks and messages")
    parser.add_argument("--track", type=int, default=0, help="Track index for editing")
    parser.add_argument("--transpose", type=int, help="Transpose notes by semitones")
    parser.add_argument("--quantize", type=int, help="Quantize timing with step in ticks")
    parser.add_argument("--output", default="edited.mid", help="Output MIDI file path")
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    if args.gui:
        from .gui import launch_gui

        launch_gui(args.file)
        return

    if not args.file:
        raise SystemExit("--file is required unless --gui is used")

    editor = MidiEditor(args.file)

    if args.list:
        print("Tracks:")
        for index, name in editor.list_tracks():
            print(f"  {index}: {name}")
        print("\nTrack info:")
        info = editor.get_track_info(args.track)
        for key, value in info.items():
            print(f"  {key}: {value}")

    if args.transpose is not None:
        editor.transpose(args.track, args.transpose)
        print(f"Transposed track {args.track} by {args.transpose} semitones.")

    if args.quantize is not None:
        editor.quantize(args.track, args.quantize)
        print(f"Quantized track {args.track} with step {args.quantize}.")

    if args.transpose is not None or args.quantize is not None:
        editor.save(args.output)
        print(f"Saved edited file to {args.output}")


if __name__ == "__main__":
    main()
