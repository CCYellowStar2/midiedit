from __future__ import annotations

from dataclasses import dataclass

from mido import Message, MetaMessage, MidiFile, MidiTrack


@dataclass
class MidiNote:
    start: int
    end: int
    note: int
    velocity: int = 64
    channel: int = 0
    muted: bool = False

    @property
    def duration(self) -> int:
        return max(1, self.end - self.start)


def _is_note_on(msg: Message) -> bool:
    return msg.type == "note_on" and getattr(msg, "velocity", 0) > 0


def _is_note_end(msg: Message) -> bool:
    return msg.type == "note_off" or (
        msg.type == "note_on" and getattr(msg, "velocity", 0) == 0
    )


def _is_note_message(msg: Message) -> bool:
    return msg.type in ("note_on", "note_off")


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, int(value)))


class MidiEditor:
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.midi = MidiFile(file_path, clip=True)
        self._muted_signatures: dict[int, set[tuple[int, int, int]]] = {}

    def list_tracks(self) -> list[tuple[int, str]]:
        return [(i, track.name or f"Track {i}") for i, track in enumerate(self.midi.tracks)]

    def list_messages(self, track_index: int = 0) -> list[Message]:
        return list(self.midi.tracks[track_index])

    def save(self, output_path: str) -> None:
        self.midi.save(output_path)

    def transpose(self, track_index: int, semitones: int) -> None:
        track = self.midi.tracks[track_index]
        for msg in track:
            if msg.type in ("note_on", "note_off") and hasattr(msg, "note"):
                msg.note = max(0, min(127, msg.note + semitones))

    def quantize(self, track_index: int, step: int = 120) -> None:
        if step <= 0:
            raise ValueError("step must be greater than 0")

        notes = self.get_notes(track_index)
        for note in notes:
            start = round(note.start / step) * step
            end = round(note.end / step) * step
            if end <= start:
                end = start + step
            note.start = start
            note.end = end

        self.replace_track_notes(track_index, notes)

    def get_track_info(self, track_index: int = 0) -> dict:
        track = self.midi.tracks[track_index]
        note_on = sum(1 for msg in track if msg.type == "note_on")
        note_off = sum(1 for msg in track if msg.type == "note_off")
        return {
            "name": track.name or f"Track {track_index}",
            "messages": len(track),
            "note_on": note_on,
            "note_off": note_off,
        }

    def get_notes(self, track_index: int = 0) -> list[MidiNote]:
        track = self.midi.tracks[track_index]
        pending: dict[tuple[int, int], list[tuple[int, int]]] = {}
        notes: list[MidiNote] = []
        absolute_time = 0

        for msg in track:
            absolute_time += msg.time
            if _is_note_on(msg):
                key = (getattr(msg, "channel", 0), msg.note)
                pending.setdefault(key, []).append((absolute_time, msg.velocity))
            elif _is_note_end(msg):
                key = (getattr(msg, "channel", 0), msg.note)
                starts = pending.get(key)
                if not starts:
                    continue

                start, velocity = starts.pop(0)
                if not starts:
                    pending.pop(key, None)

                note_obj = MidiNote(
                    start=start,
                    end=max(start + 1, absolute_time),
                    note=msg.note,
                    velocity=velocity,
                    channel=key[0],
                )
                muted_set = self._muted_signatures.get(track_index, set())
                if (msg.note, key[0], start) in muted_set:
                    note_obj.muted = True
                notes.append(note_obj)

        return sorted(notes, key=lambda item: (item.start, item.note, item.end))

    def replace_track_notes(self, track_index: int, notes: list[MidiNote]) -> None:
        original_track = self.midi.tracks[track_index]
        events = []
        absolute_time = 0
        order = 0
        end_of_track_time = 0

        for msg in original_track:
            absolute_time += msg.time
            if msg.type == "end_of_track":
                end_of_track_time = max(end_of_track_time, absolute_time)
                continue
            if _is_note_message(msg):
                continue

            events.append((absolute_time, 0, order, msg.copy(time=0)))
            order += 1

        normalized_notes = []
        for item in notes:
            start = max(0, int(item.start))
            end = max(start + 1, int(item.end))
            normalized_notes.append(
                MidiNote(
                    start=start,
                    end=end,
                    note=_clamp(item.note, 0, 127),
                    velocity=_clamp(item.velocity, 1, 127),
                    channel=_clamp(item.channel, 0, 15),
                    muted=item.muted,
                )
            )

        self._muted_signatures[track_index] = {
            (n.note, n.channel, n.start) for n in normalized_notes if n.muted
        }

        for item in normalized_notes:
            events.append(
                (
                    item.start,
                    2,
                    order,
                    Message(
                        "note_on",
                        note=item.note,
                        velocity=item.velocity,
                        channel=item.channel,
                        time=0,
                    ),
                )
            )
            order += 1
            events.append(
                (
                    item.end,
                    1,
                    order,
                    Message(
                        "note_off",
                        note=item.note,
                        velocity=0,
                        channel=item.channel,
                        time=0,
                    ),
                )
            )
            order += 1

        last_event_time = max(
            [event[0] for event in events] + [end_of_track_time],
            default=0,
        )
        events.append(
            (
                last_event_time,
                3,
                order,
                MetaMessage("end_of_track", time=0),
            )
        )
        events.sort(key=lambda event: (event[0], event[1], event[2]))

        new_track = MidiTrack()
        last_time = 0
        for event_time, _, _, msg in events:
            new_track.append(msg.copy(time=max(0, event_time - last_time)))
            last_time = event_time

        self.midi.tracks[track_index] = new_track
