from __future__ import annotations

import copy
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass

import mido
from mido import Message, MetaMessage, MidiFile, MidiTrack, tick2second


DoneCallback = Callable[[Exception | None, bool], None]
ProgressCallback = Callable[[int], None]
PreviewDoneCallback = Callable[[Exception], None]


@dataclass(frozen=True)
class PlaybackOptions:
    lift_mute_controllers: bool = False
    include_silent_control_tracks: bool = False
    start_tick: int = 0
    volume_percent: int = 100
    scale_note_velocity: bool = True
    metronome_enabled: bool = False
    metronome_velocity: int = 90
    metronome_channel: int = 9
    metronome_accent_note: int = 76
    metronome_beat_note: int = 77
    loop_enabled: bool = False
    loop_start_tick: int = 0
    loop_end_tick: int = 0
    muted_track_indexes: tuple[int, ...] = ()
    solo_track_indexes: tuple[int, ...] = ()
    track_volume_percent: tuple[tuple[int, int], ...] = ()
    track_pan_values: tuple[tuple[int, int], ...] = ()


def list_output_ports() -> list[str]:
    try:
        return mido.get_output_names()
    except Exception:
        return []


class MidiNotePreviewer:
    def __init__(self):
        self._lock = threading.Lock()
        self._port = None
        self._output_name: str | None = None
        self._closed = False

    def preview(
        self,
        output_name: str | None,
        note: int,
        channel: int = 0,
        velocity: int = 80,
        program: int | None = None,
        pan: int = 64,
        duration: float = 0.22,
        volume_percent: int = 100,
        scale_note_velocity: bool = True,
        done_callback: PreviewDoneCallback | None = None,
    ) -> None:
        thread = threading.Thread(
            target=self._run_preview,
            args=(
                output_name,
                note,
                channel,
                velocity,
                program,
                pan,
                duration,
                volume_percent,
                scale_note_velocity,
                done_callback,
            ),
            name="midi-note-preview",
            daemon=True,
        )
        thread.start()

    def close(self) -> None:
        with self._lock:
            self._closed = True
            if self._port is not None:
                self._send_all_notes_off(self._port)
                self._port.close()
                self._port = None

    def _run_preview(
        self,
        output_name: str | None,
        note: int,
        channel: int,
        velocity: int,
        program: int | None,
        pan: int,
        duration: float,
        volume_percent: int,
        scale_note_velocity: bool,
        done_callback: PreviewDoneCallback | None,
    ) -> None:
        try:
            note = max(0, min(127, int(note)))
            channel = max(0, min(15, int(channel)))
            velocity = max(1, min(127, int(velocity)))
            if scale_note_velocity:
                velocity = self._scale_7bit(velocity, volume_percent, keep_nonzero=True)
            duration = max(0.04, min(2.0, float(duration)))

            with self._lock:
                if self._closed:
                    return
                port = self._ensure_port(output_name)
                self._send_preview_state(port, channel, program, pan, volume_percent)
                port.send(
                    Message(
                        "note_on",
                        channel=channel,
                        note=note,
                        velocity=velocity,
                        time=0,
                    )
                )

            time.sleep(duration)

            with self._lock:
                if self._closed or self._port is None:
                    return
                self._port.send(
                    Message(
                        "note_off",
                        channel=channel,
                        note=note,
                        velocity=0,
                        time=0,
                    )
                )
        except Exception as exc:
            if done_callback:
                done_callback(exc)

    def _ensure_port(self, output_name: str | None):
        if self._port is not None and self._output_name == output_name:
            return self._port

        if self._port is not None:
            self._send_all_notes_off(self._port)
            self._port.close()

        self._port = mido.open_output(output_name) if output_name else mido.open_output()
        self._output_name = output_name
        return self._port

    def _send_preview_state(
        self,
        port,
        channel: int,
        program: int | None,
        pan: int,
        volume_percent: int,
    ) -> None:
        for control, value in (
            (7, self._scale_7bit(100, volume_percent)),
            (11, 127),
            (10, max(0, min(127, int(pan)))),
        ):
            port.send(
                Message(
                    "control_change",
                    channel=channel,
                    control=control,
                    value=value,
                    time=0,
                )
            )
        port.send(Message("pitchwheel", channel=channel, pitch=0, time=0))
        if program is not None:
            port.send(
                Message(
                    "program_change",
                    channel=channel,
                    program=max(0, min(127, int(program))),
                    time=0,
                )
            )

    def _scale_7bit(
        self,
        value: int,
        volume_percent: int,
        keep_nonzero: bool = False,
    ) -> int:
        percent = max(0, min(500, int(volume_percent)))
        scaled = round(max(0, min(127, int(value))) * percent / 100)
        if keep_nonzero and value > 0 and percent > 0:
            scaled = max(1, scaled)
        return max(0, min(127, scaled))

    def _send_all_notes_off(self, port) -> None:
        for channel in range(16):
            for control in (120, 123):
                port.send(
                    Message(
                        "control_change",
                        channel=channel,
                        control=control,
                        value=0,
                        time=0,
                    )
                )


def summarize_tracks(midi: MidiFile) -> list[dict[str, object]]:
    summaries: list[dict[str, object]] = []
    for index, track in enumerate(midi.tracks):
        absolute_time = 0
        name = track.name or f"Track {index}"
        note_on = 0
        channels = set()
        programs = set()
        midi_ports = set()
        zero_volume_ticks = []
        zero_expression_ticks = []

        for msg in track:
            absolute_time += msg.time
            if msg.type == "track_name":
                name = msg.name
            elif msg.type == "midi_port":
                midi_ports.add(msg.port)
            elif not getattr(msg, "is_meta", False):
                if hasattr(msg, "channel"):
                    channels.add(msg.channel + 1)
                if msg.type == "program_change":
                    programs.add(msg.program)
                elif msg.type == "control_change":
                    if msg.control == 7 and msg.value == 0:
                        zero_volume_ticks.append(absolute_time)
                    elif msg.control == 11 and msg.value == 0:
                        zero_expression_ticks.append(absolute_time)
                elif msg.type == "note_on" and getattr(msg, "velocity", 0) > 0:
                    note_on += 1

        summaries.append(
            {
                "index": index,
                "name": name,
                "messages": len(track),
                "note_on": note_on,
                "channels": sorted(channels),
                "programs": sorted(programs),
                "midi_ports": sorted(midi_ports),
                "zero_volume_ticks": zero_volume_ticks,
                "zero_expression_ticks": zero_expression_ticks,
            }
        )

    return summaries


def _track_has_notes(track: MidiTrack) -> bool:
    return any(
        msg.type == "note_on" and getattr(msg, "velocity", 0) > 0
        for msg in track
    )


def _event_priority(msg) -> int:
    if msg.type == "set_tempo":
        return 0
    if msg.type == "control_change":
        return 1
    if msg.type == "program_change":
        return 2
    if msg.type in ("pitchwheel", "aftertouch", "polytouch"):
        return 3
    if msg.type == "note_off":
        return 4
    if msg.type == "note_on" and getattr(msg, "velocity", 0) == 0:
        return 4
    if msg.type == "note_on":
        return 5
    return 3


def _is_note_on(msg) -> bool:
    return msg.type == "note_on" and getattr(msg, "velocity", 0) > 0


def _is_note_end(msg) -> bool:
    return msg.type == "note_off" or (
        msg.type == "note_on" and getattr(msg, "velocity", 0) == 0
    )


def _scale_7bit_value(value: int, percent: int, keep_nonzero: bool = False) -> int:
    percent = max(0, min(500, int(percent)))
    value = max(0, min(127, int(value)))
    scaled = round(value * percent / 100)
    if keep_nonzero and value > 0 and percent > 0:
        scaled = max(1, scaled)
    return max(0, min(127, scaled))


def _apply_track_volume(msg, track_index: int, track_volume_percent: Mapping[int, int]):
    percent = track_volume_percent.get(track_index, 100)
    if percent == 100:
        return msg
    if msg.type == "note_on" and getattr(msg, "velocity", 0) > 0:
        return msg.copy(
            velocity=_scale_7bit_value(msg.velocity, percent, keep_nonzero=True)
        )
    return msg


def _track_pan_message(channel: int, value: int) -> Message:
    return Message(
        "control_change",
        channel=max(0, min(15, int(channel))),
        control=10,
        value=max(0, min(127, int(value))),
        time=0,
    )


def _time_signature_events(midi: MidiFile) -> list[tuple[int, int, int]]:
    events = [(0, 4, 4)]
    for track in midi.tracks:
        absolute_time = 0
        for msg in track:
            absolute_time += msg.time
            if msg.type == "time_signature":
                events.append(
                    (
                        absolute_time,
                        max(1, int(msg.numerator)),
                        max(1, int(msg.denominator)),
                    )
                )

    merged: list[tuple[int, int, int]] = []
    for tick, numerator, denominator in sorted(events, key=lambda item: item[0]):
        if merged and merged[-1][0] == tick:
            merged[-1] = (tick, numerator, denominator)
        else:
            merged.append((tick, numerator, denominator))
    return merged


def _add_metronome_events(
    events: list[tuple[int, int, int, int, Message]],
    midi: MidiFile,
    start_tick: int,
    end_tick: int,
    order: int,
    velocity: int,
    channel: int,
    accent_note: int,
    beat_note: int,
) -> int:
    if end_tick <= start_tick:
        return order

    velocity = max(1, min(127, int(velocity)))
    channel = max(0, min(15, int(channel)))
    accent_note = max(0, min(127, int(accent_note)))
    beat_note = max(0, min(127, int(beat_note)))
    note_length = max(1, min(30, midi.ticks_per_beat // 8 or 1))
    signatures = _time_signature_events(midi)

    for index, (segment_start, numerator, denominator) in enumerate(signatures):
        segment_end = signatures[index + 1][0] if index + 1 < len(signatures) else end_tick
        segment_end = min(segment_end, end_tick)
        if segment_end <= start_tick or segment_start >= end_tick:
            continue

        beat_length = max(1, round(midi.ticks_per_beat * 4 / denominator))
        bar_length = beat_length * numerator
        audible_start = max(start_tick, segment_start)
        beat_index = max(0, (audible_start - segment_start + beat_length - 1) // beat_length)
        click_tick = segment_start + beat_index * beat_length

        while click_tick < segment_end:
            is_bar_start = (click_tick - segment_start) % bar_length == 0
            note = accent_note if is_bar_start else beat_note
            relative_tick = click_tick - start_tick
            events.append(
                (
                    relative_tick,
                    5,
                    -2,
                    order,
                    Message(
                        "note_on",
                        channel=channel,
                        note=note,
                        velocity=velocity,
                        time=0,
                    ),
                )
            )
            order += 1
            note_off_tick = min(relative_tick + note_length, end_tick - start_tick)
            events.append(
                (
                    note_off_tick,
                    4,
                    -2,
                    order,
                    Message(
                        "note_off",
                        channel=channel,
                        note=note,
                        velocity=0,
                        time=0,
                    ),
                )
            )
            order += 1
            click_tick += beat_length

    return order


def _remember_prestart_state(
    msg,
    tempo_state: dict[str, object],
    control_states: dict[tuple[int, int], Message],
    program_states: dict[int, Message],
    pitch_states: dict[int, Message],
    active_notes: dict[tuple[int, int], list[Message]],
) -> None:
    if msg.type == "set_tempo":
        tempo_state["message"] = msg.copy(time=0)
        return
    if getattr(msg, "is_meta", False):
        return

    if msg.type == "control_change" and msg.control not in (120, 121, 123):
        control_states[(msg.channel, msg.control)] = msg.copy(time=0)
    elif msg.type == "program_change":
        program_states[msg.channel] = msg.copy(time=0)
    elif msg.type == "pitchwheel":
        pitch_states[msg.channel] = msg.copy(time=0)

    if _is_note_on(msg):
        active_notes.setdefault((msg.channel, msg.note), []).append(msg.copy(time=0))
    elif _is_note_end(msg):
        key = (msg.channel, msg.note)
        pending = active_notes.get(key)
        if pending:
            pending.pop(0)
            if not pending:
                active_notes.pop(key, None)


def build_playback_track(
    midi: MidiFile,
    track_index: int | None = None,
    include_silent_control_tracks: bool = False,
    start_tick: int = 0,
    end_tick: int | None = None,
    metronome_enabled: bool = False,
    metronome_velocity: int = 90,
    metronome_channel: int = 9,
    metronome_accent_note: int = 76,
    metronome_beat_note: int = 77,
    muted_track_indexes: tuple[int, ...] = (),
    solo_track_indexes: tuple[int, ...] = (),
    track_volume_percent: Mapping[int, int] | None = None,
    track_pan_values: Mapping[int, int] | None = None,
) -> MidiTrack:
    start_tick = max(0, int(start_tick))
    bounded_end_tick = None if end_tick is None else max(start_tick, int(end_tick))
    muted_track_set = set(muted_track_indexes)
    solo_track_set = set(solo_track_indexes)
    track_volume_percent = track_volume_percent or {}
    track_pan_values = track_pan_values or {}

    if track_index is None:
        note_track_indexes = {
            index for index, track in enumerate(midi.tracks) if _track_has_notes(track)
        }
        if include_silent_control_tracks:
            playable_track_indexes = set(range(len(midi.tracks)))
        else:
            playable_track_indexes = note_track_indexes
        if solo_track_set:
            playable_track_indexes &= solo_track_set
        else:
            playable_track_indexes -= muted_track_set
    else:
        if not 0 <= track_index < len(midi.tracks):
            raise IndexError(f"track index out of range: {track_index}")

        playable_track_indexes = {track_index}

    events = []
    order = 0
    tempo_state: dict[str, object] = {}
    control_states: dict[tuple[int, int], Message] = {}
    program_states: dict[int, Message] = {}
    pitch_states: dict[int, Message] = {}
    active_notes: dict[tuple[int, int], list[Message]] = {}
    playable_end_tick = start_tick

    for index, track in enumerate(midi.tracks):
        absolute_time = 0
        for msg in track:
            absolute_time += msg.time
            if index in playable_track_indexes:
                playable_end_tick = max(playable_end_tick, absolute_time)
            if msg.type == "end_of_track":
                continue

            if msg.type == "set_tempo" or (
                index in playable_track_indexes and not getattr(msg, "is_meta", False)
            ):
                event_msg = msg.copy(time=0)
                pan_event_msg = None
                if index in playable_track_indexes:
                    event_msg = _apply_track_volume(event_msg, index, track_volume_percent)
                    pan_value = track_pan_values.get(index)
                    if pan_value is not None and hasattr(event_msg, "channel"):
                        pan_value = max(0, min(127, int(pan_value)))
                        if event_msg.type == "control_change" and event_msg.control == 10:
                            event_msg = event_msg.copy(value=pan_value)
                        elif _is_note_on(event_msg):
                            pan_event_msg = _track_pan_message(event_msg.channel, pan_value)
            else:
                continue

            if absolute_time < start_tick:
                _remember_prestart_state(
                    event_msg,
                    tempo_state,
                    control_states,
                    program_states,
                    pitch_states,
                    active_notes,
                )
            elif bounded_end_tick is None or absolute_time < bounded_end_tick:
                if pan_event_msg is not None:
                    events.append(
                        (
                            absolute_time - start_tick,
                            1,
                            index,
                            order,
                            pan_event_msg,
                        )
                    )
                    order += 1
                events.append(
                    (
                        absolute_time - start_tick,
                        _event_priority(event_msg),
                        index,
                        order,
                        event_msg,
                    )
                )
                order += 1

    if start_tick > 0:
        chase_messages = []
        if "message" in tempo_state:
            chase_messages.append(tempo_state["message"])
        chase_messages.extend(
            control_states[key]
            for key in sorted(control_states, key=lambda item: (item[0], item[1]))
        )
        chase_messages.extend(program_states[channel] for channel in sorted(program_states))
        chase_messages.extend(pitch_states[channel] for channel in sorted(pitch_states))
        for key in sorted(active_notes):
            chase_messages.extend(active_notes[key])

        for msg in chase_messages:
            events.append((0, _event_priority(msg), -1, order, msg.copy(time=0)))
            order += 1

    playback_end_tick = playable_end_tick if bounded_end_tick is None else bounded_end_tick

    if metronome_enabled:
        order = _add_metronome_events(
            events,
            midi,
            start_tick,
            playback_end_tick,
            order,
            metronome_velocity,
            metronome_channel,
            metronome_accent_note,
            metronome_beat_note,
        )

    if bounded_end_tick is not None:
        events.append(
            (
                bounded_end_tick - start_tick,
                99,
                999999,
                order,
                MetaMessage("end_of_track", time=0),
            )
        )

    events.sort(key=lambda event: (event[0], event[1], event[2], event[3]))

    playback_track = MidiTrack()
    last_time = 0
    for absolute_time, _, _, _, msg in events:
        playback_track.append(msg.copy(time=max(0, absolute_time - last_time)))
        last_time = absolute_time

    return playback_track


class MidiPlayback:
    def __init__(
        self,
        midi: MidiFile,
        output_name: str | None = None,
        track_index: int | None = None,
        done_callback: DoneCallback | None = None,
        progress_callback: ProgressCallback | None = None,
        options: PlaybackOptions | None = None,
    ):
        self.midi = copy.deepcopy(midi)
        self.output_name = output_name
        self.track_index = track_index
        self.done_callback = done_callback
        self.progress_callback = progress_callback
        self.options = options or PlaybackOptions()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_progress_time = 0.0
        self._progress_interval = 0.05
        self._current_tick = max(0, int(self.options.start_tick))

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="midi-playback", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def _run(self) -> None:
        error: Exception | None = None
        port = None
        try:
            if self.output_name:
                port = mido.open_output(self.output_name)
            else:
                port = mido.open_output()

            self._reset_port(port)
            self._play_to_port(port)
        except Exception as exc:
            error = exc
        finally:
            stopped = self._stop_event.is_set()
            if port is not None:
                self._send_all_notes_off(port)
                port.close()
            if self.done_callback:
                self.done_callback(error, stopped)

    def _play_to_port(self, port) -> None:
        loop_bounds = self._loop_bounds()
        if loop_bounds is None:
            start_time = time.monotonic()
            self._notify_progress(self.options.start_tick, force=True)
            _, final_tick, _ = self._play_segment(
                port,
                max(0, int(self.options.start_tick)),
                None,
                start_time,
                0.0,
            )
            final_tick = self._current_tick if self._stop_event.is_set() else final_tick
            self._notify_progress(final_tick, force=True)
            return

        loop_start, loop_end = loop_bounds
        current_start = max(0, int(self.options.start_tick))
        if not loop_start <= current_start < loop_end:
            current_start = loop_start

        start_time = time.monotonic()
        elapsed_seconds = 0.0
        self._notify_progress(current_start, force=True)
        while not self._stop_event.is_set():
            completed, final_tick, elapsed_seconds = self._play_segment(
                port,
                current_start,
                loop_end,
                start_time,
                elapsed_seconds,
            )
            if not completed or self._stop_event.is_set():
                self._notify_progress(self._current_tick, force=True)
                return

            self._send_all_notes_off(port)
            current_start = loop_start
            start_time = time.monotonic()
            elapsed_seconds = 0.0
            self._notify_progress(loop_start, force=True)

        self._notify_progress(self._current_tick, force=True)

    def _loop_bounds(self) -> tuple[int, int] | None:
        if not self.options.loop_enabled:
            return None

        loop_start = max(0, int(self.options.loop_start_tick))
        loop_end = max(0, int(self.options.loop_end_tick))
        if loop_end <= loop_start:
            return None
        return loop_start, loop_end

    def _play_segment(
        self,
        port,
        segment_start_tick: int,
        segment_end_tick: int | None,
        start_time: float,
        elapsed_seconds: float,
    ) -> tuple[bool, int, float]:
        tempo = 500000
        playback_track = build_playback_track(
            self.midi,
            self.track_index,
            include_silent_control_tracks=self.options.include_silent_control_tracks,
            start_tick=segment_start_tick,
            end_tick=segment_end_tick,
            metronome_enabled=self.options.metronome_enabled,
            metronome_velocity=self.options.metronome_velocity,
            metronome_channel=self.options.metronome_channel,
            metronome_accent_note=self.options.metronome_accent_note,
            metronome_beat_note=self.options.metronome_beat_note,
            muted_track_indexes=self.options.muted_track_indexes,
            solo_track_indexes=self.options.solo_track_indexes,
            track_volume_percent=dict(self.options.track_volume_percent),
            track_pan_values=dict(self.options.track_pan_values),
        )
        current_tick = segment_start_tick
        self._notify_progress(current_tick, force=True)

        for msg in playback_track:
            next_tick = current_tick + msg.time
            delay = tick2second(msg.time, self.midi.ticks_per_beat, tempo)
            elapsed_seconds += delay
            if not self._wait_until(start_time + elapsed_seconds, current_tick, next_tick, delay):
                return False, self._current_tick, elapsed_seconds

            current_tick = next_tick
            self._notify_progress(current_tick)

            if msg.type == "set_tempo":
                tempo = msg.tempo
                continue
            if getattr(msg, "is_meta", False):
                continue

            port.send(self._prepare_message(msg))

        return True, current_tick, elapsed_seconds

    def _prepare_message(self, msg):
        prepared = msg
        if (
            self.options.lift_mute_controllers
            and msg.type == "control_change"
            and msg.value == 0
            and msg.control in (7, 11)
        ):
            value = 100 if msg.control == 7 else 127
            prepared = msg.copy(value=value)

        if (
            self.options.scale_note_velocity
            and prepared.type == "note_on"
            and getattr(prepared, "velocity", 0) > 0
            and not self._is_metronome_note(prepared)
        ):
            return prepared.copy(
                velocity=self._scale_7bit(prepared.velocity, keep_nonzero=True)
            )

        if prepared.type == "control_change" and prepared.control in (7, 11):
            return prepared.copy(value=self._scale_7bit(prepared.value))

        return prepared

    def _is_metronome_note(self, msg) -> bool:
        return (
            self.options.metronome_enabled
            and msg.type == "note_on"
            and msg.channel == self.options.metronome_channel
            and getattr(msg, "note", None)
            in (
                self.options.metronome_accent_note,
                self.options.metronome_beat_note,
            )
        )

    def _scale_7bit(self, value: int, keep_nonzero: bool = False) -> int:
        percent = max(0, min(500, int(self.options.volume_percent)))
        scaled = round(value * percent / 100)
        if keep_nonzero and value > 0 and percent > 0:
            scaled = max(1, scaled)
        return max(0, min(127, scaled))

    def _notify_progress(self, tick: int, force: bool = False) -> None:
        self._current_tick = max(0, int(tick))
        if self.progress_callback:
            now = time.monotonic()
            if not force and now - self._last_progress_time < self._progress_interval:
                return
            self._last_progress_time = now
            self.progress_callback(self._current_tick)

    def _wait_until(
        self,
        deadline: float,
        start_tick: int,
        end_tick: int,
        duration: float,
    ) -> bool:
        if duration <= 0:
            return not self._stop_event.is_set()

        wait_start = deadline - duration
        while True:
            if self._stop_event.is_set():
                return False

            now = time.monotonic()
            remaining = deadline - now
            if remaining <= 0:
                return True

            elapsed = max(0.0, now - wait_start)
            ratio = min(1.0, elapsed / duration)
            tick = round(start_tick + (end_tick - start_tick) * ratio)
            self._notify_progress(tick)

            if self._stop_event.wait(min(remaining, 0.01)):
                now = time.monotonic()
                elapsed = max(0.0, now - wait_start)
                ratio = min(1.0, elapsed / duration)
                self._notify_progress(round(start_tick + (end_tick - start_tick) * ratio), force=True)
                return False

    def _reset_port(self, port) -> None:
        for channel in range(16):
            for control, value in (
                (120, 0),
                (123, 0),
                (121, 0),
                (7, self._scale_7bit(100)),
                (11, self._scale_7bit(127)),
                (10, 64),
            ):
                port.send(
                    Message(
                        "control_change",
                        channel=channel,
                        control=control,
                        value=value,
                        time=0,
                    )
                )
            port.send(Message("pitchwheel", channel=channel, pitch=0, time=0))

    def _send_all_notes_off(self, port) -> None:
        for channel in range(16):
            for control in (120, 123):
                port.send(
                    Message(
                        "control_change",
                        channel=channel,
                        control=control,
                        value=0,
                        time=0,
                    )
                )
