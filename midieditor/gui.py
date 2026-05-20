from __future__ import annotations

import copy
from bisect import bisect_left, bisect_right
from fractions import Fraction
import re
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from mido import Message, MetaMessage, MidiTrack, bpm2tempo, tempo2bpm, tick2second

from .core import MidiEditor, MidiNote
from .playback import (
    MidiNotePreviewer,
    MidiPlayback,
    PlaybackOptions,
    list_output_ports,
    summarize_tracks,
)


PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
PIANO_WIDTH = 84
TEMPO_RULER_HEIGHT = 64
PITCH_HEIGHT = 12
MIN_NOTE_WIDTH = 5
NOTE_RESIZE_HANDLE_WIDTH = 8
BLACK_KEY_CLASSES = {1, 3, 6, 8, 10}
VELOCITY_LANE_GAP = 14
VELOCITY_LANE_HEIGHT = 96
VELOCITY_LANE_PAD_TOP = 10
VELOCITY_LANE_PAD_BOTTOM = 18
OVERVIEW_HEIGHT = 42
DEFAULT_OUTPUT_LABEL = "默认输出"
NOTE_VALUE_CHOICES: tuple[tuple[str, Fraction], ...] = (
    ("1/1 全音符（4拍）", Fraction(4, 1)),
    ("1/2 二分音符（2拍）", Fraction(2, 1)),
    ("1/4 四分音符（1拍）", Fraction(1, 1)),
    ("1/8 八分音符（1/2拍）", Fraction(1, 2)),
    ("1/16 十六分音符（1/4拍）", Fraction(1, 4)),
    ("1/32 三十二分音符（1/8拍）", Fraction(1, 8)),
)
NOTE_VALUE_MAP = dict(NOTE_VALUE_CHOICES)
DEFAULT_QUANTIZE_LABEL = "1/4 四分音符（1拍）"
DEFAULT_DURATION_LABEL = "1/2 二分音符（2拍）"
SNAP_MODE_CHOICES: tuple[tuple[str, Fraction | None], ...] = (
    ("关闭", None),
    ("1/4 四分音符（1拍）", Fraction(1, 1)),
    ("1/8 八分音符（1/2拍）", Fraction(1, 2)),
    ("1/16 十六分音符（1/4拍）", Fraction(1, 4)),
    ("1/8 三连音（1/3拍）", Fraction(1, 3)),
)
SNAP_MODE_MAP = dict(SNAP_MODE_CHOICES)
SNAP_MODE_LABELS = tuple(label for label, _ in SNAP_MODE_CHOICES)
CONTROLLER_LANE_CHOICES: tuple[tuple[str, str, int | None], ...] = (
    ("velocity", "力度", None),
    ("volume", "音量 CC7", 7),
    ("expression", "表情 CC11", 11),
    ("pan", "声像 CC10", 10),
    ("sustain", "延音 CC64", 64),
)
CONTROLLER_LANE_LABELS = tuple(label for _, label, _ in CONTROLLER_LANE_CHOICES)
DEFAULT_CONTROLLER_LANE_LABEL = CONTROLLER_LANE_LABELS[0]
CONTROLLER_LANE_BY_LABEL = {
    label: (lane_id, control) for lane_id, label, control in CONTROLLER_LANE_CHOICES
}
TRACK_COLOR_PALETTE = (
    "#2563eb",
    "#dc2626",
    "#16a34a",
    "#9333ea",
    "#ea580c",
    "#0891b2",
    "#ca8a04",
    "#be123c",
    "#4f46e5",
    "#0d9488",
    "#c026d3",
    "#65a30d",
    "#0284c7",
    "#db2777",
    "#7c3aed",
    "#059669",
)
NO_PENDING_RESUME = object()
GM_PROGRAM_NAMES = (
    "Acoustic Grand Piano",
    "Bright Acoustic Piano",
    "Electric Grand Piano",
    "Honky-tonk Piano",
    "Electric Piano 1",
    "Electric Piano 2",
    "Harpsichord",
    "Clavinet",
    "Celesta",
    "Glockenspiel",
    "Music Box",
    "Vibraphone",
    "Marimba",
    "Xylophone",
    "Tubular Bells",
    "Dulcimer",
    "Drawbar Organ",
    "Percussive Organ",
    "Rock Organ",
    "Church Organ",
    "Reed Organ",
    "Accordion",
    "Harmonica",
    "Tango Accordion",
    "Acoustic Guitar (nylon)",
    "Acoustic Guitar (steel)",
    "Electric Guitar (jazz)",
    "Electric Guitar (clean)",
    "Electric Guitar (muted)",
    "Overdriven Guitar",
    "Distortion Guitar",
    "Guitar Harmonics",
    "Acoustic Bass",
    "Electric Bass (finger)",
    "Electric Bass (pick)",
    "Fretless Bass",
    "Slap Bass 1",
    "Slap Bass 2",
    "Synth Bass 1",
    "Synth Bass 2",
    "Violin",
    "Viola",
    "Cello",
    "Contrabass",
    "Tremolo Strings",
    "Pizzicato Strings",
    "Orchestral Harp",
    "Timpani",
    "String Ensemble 1",
    "String Ensemble 2",
    "Synth Strings 1",
    "Synth Strings 2",
    "Choir Aahs",
    "Voice Oohs",
    "Synth Voice",
    "Orchestra Hit",
    "Trumpet",
    "Trombone",
    "Tuba",
    "Muted Trumpet",
    "French Horn",
    "Brass Section",
    "Synth Brass 1",
    "Synth Brass 2",
    "Soprano Sax",
    "Alto Sax",
    "Tenor Sax",
    "Baritone Sax",
    "Oboe",
    "English Horn",
    "Bassoon",
    "Clarinet",
    "Piccolo",
    "Flute",
    "Recorder",
    "Pan Flute",
    "Blown Bottle",
    "Shakuhachi",
    "Whistle",
    "Ocarina",
    "Lead 1 (square)",
    "Lead 2 (sawtooth)",
    "Lead 3 (calliope)",
    "Lead 4 (chiff)",
    "Lead 5 (charang)",
    "Lead 6 (voice)",
    "Lead 7 (fifths)",
    "Lead 8 (bass + lead)",
    "Pad 1 (new age)",
    "Pad 2 (warm)",
    "Pad 3 (polysynth)",
    "Pad 4 (choir)",
    "Pad 5 (bowed)",
    "Pad 6 (metallic)",
    "Pad 7 (halo)",
    "Pad 8 (sweep)",
    "FX 1 (rain)",
    "FX 2 (soundtrack)",
    "FX 3 (crystal)",
    "FX 4 (atmosphere)",
    "FX 5 (brightness)",
    "FX 6",
    "FX 7 (echoes)",
    "FX 8 (sci-fi)",
    "Sitar",
    "Banjo",
    "Shamisen",
    "Koto",
    "Kalimba",
    "Bag Pipe",
    "Fiddle",
    "Shanai",
    "Tinkle Bell",
    "Agogo",
    "Steel Drums",
    "Woodblock",
    "Taiko Drum",
    "Melodic Tom",
    "Synth Drum",
    "Reverse Cymbal",
    "Guitar Fret Noise",
    "Breath Noise",
    "Seashore",
    "Bird Tweet",
    "Telephone Ring",
    "Helicopter",
    "Applause",
    "Gunshot",
)
GM_PROGRAM_LABELS = tuple(
    f"{program + 1:03d} {name}" for program, name in enumerate(GM_PROGRAM_NAMES)
)


class MidiEditorApp:
    def __init__(self, root: tk.Tk, file_path: str | None = None):
        self.root = root
        self.root.title("MIDI 可视化编辑器")
        self.root.geometry("1180x760")
        self.root.minsize(1080, 560)

        self.editor: MidiEditor | None = None
        self.file_path: str | None = None
        self.track_index: int | None = None
        self.notes: list[MidiNote] = []
        self.selected_note_index: int | None = None
        self.selected_note_indexes: set[int] = set()
        self.clipboard_notes: list[MidiNote] = []
        self._muted_note_restore: list[tuple[int, int, int, int, int]] | None = None
        self.drag_state: dict | None = None
        self.playback: MidiPlayback | None = None
        self.note_previewer = MidiNotePreviewer()
        self._stop_requested = False
        self._playback_stop_reason = "stop"
        self._pending_resume_track_index = NO_PENDING_RESUME
        self._tempo_cache: tuple[list[int], list[tuple[int, int, float]]] | None = None
        self._time_signature_cache: tuple[list[int], list[tuple[int, int, int, int, int, int]]] | None = None
        self.undo_stack: list[dict[str, object]] = []
        self.redo_stack: list[dict[str, object]] = []
        self.max_undo_steps = 50
        self.playhead_tick = 0
        self.dirty = False
        self.track_dirty = False
        self.pixels_per_tick = 0.12
        self.track_mute_states: dict[int, bool] = {}
        self.track_solo_states: dict[int, bool] = {}
        self.track_volume_percent: dict[int, int] = {}
        self.track_pan_values: dict[int, int] = {}
        self.track_colors: dict[int, str] = {}
        self.reference_notes_cache: dict[int, list[MidiNote]] = {}
        self._note_view_index: tuple[list[tuple[int, int]], list[tuple[int, int]]] | None = None
        self._reference_note_view_indexes: dict[int, tuple[list[tuple[int, int]], list[tuple[int, int]]]] = {}
        self._overview_total_ticks = 1
        self._overview_dragging = False
        self._meta_cache_valid: bool = False
        self._sticky_redraw_after_id: str | None = None
        self._sticky_redraw_needed: bool = False

        self.lift_mute_controllers_var = tk.BooleanVar(value=False)
        self.include_silent_control_tracks_var = tk.BooleanVar(value=False)
        self.output_port_var = tk.StringVar(value=DEFAULT_OUTPUT_LABEL)
        self.playback_start_var = tk.IntVar(value=0)
        self.playback_position_var = tk.StringVar(value="1.1.000")
        self.playback_time_var = tk.StringVar(value="00:00.000")
        self.loop_enabled_var = tk.BooleanVar(value=False)
        self.loop_start_var = tk.StringVar(value="1.1.000")
        self.loop_end_var = tk.StringVar(value="2.1.000")
        self.playback_volume_var = tk.IntVar(value=150)
        self.preserve_velocity_var = tk.BooleanVar(value=False)
        self.metronome_enabled_var = tk.BooleanVar(value=False)
        self.metronome_velocity_var = tk.IntVar(value=90)
        self.transpose_var = tk.IntVar(value=0)
        self.quantize_choice_var = tk.StringVar(value=DEFAULT_QUANTIZE_LABEL)
        self.duration_choice_var = tk.StringVar(value=DEFAULT_DURATION_LABEL)
        self.velocity_var = tk.IntVar(value=80)
        self.controller_lane_var = tk.StringVar(value=DEFAULT_CONTROLLER_LANE_LABEL)
        self.track_mute_var = tk.BooleanVar(value=False)
        self.track_solo_var = tk.BooleanVar(value=False)
        self.track_volume_var = tk.IntVar(value=100)
        self.track_pan_var = tk.IntVar(value=0)
        self.note_property_status_var = tk.StringVar(value="未选中音符")
        self.note_property_start_var = tk.StringVar(value="")
        self.note_property_duration_var = tk.StringVar(value="")
        self.note_property_duration_label_var = tk.StringVar(value="")
        self.note_property_pitch_var = tk.StringVar(value="")
        self.note_property_velocity_var = tk.StringVar(value="80")
        self.note_property_channel_var = tk.StringVar(value="1")
        self._note_property_snapshot: dict[str, object] | None = None
        self.show_reference_tracks_var = tk.BooleanVar(value=False)
        self.bpm_var = tk.StringVar(value="120")
        self.time_signature_var = tk.StringVar(value="4/4")
        self.program_channel_var = tk.StringVar(value="1")
        self.program_var = tk.StringVar(value=GM_PROGRAM_LABELS[0])
        self.status_var = tk.StringVar(value="就绪")
        self.file_var = tk.StringVar(value="未加载文件")

        self._build_ui()
        self._bind_shortcuts()

        if file_path:
            self.open_file(file_path)
        else:
            self._draw_empty_canvas()

    def _build_ui(self) -> None:
        self._build_menu()

        container = ttk.Frame(self.root)
        container.pack(fill=tk.BOTH, expand=True)

        toolbar_area = ttk.Frame(container, padding=(8, 6, 8, 4))
        toolbar_area.pack(fill=tk.X)
        
        self.toolbar_area = toolbar_area
        
        # 强制固定为 4 行，确保所有屏幕缩放比例下都能放下
        self.row0 = ttk.Frame(toolbar_area)
        self.row0.pack(fill=tk.X, pady=(0, 2))
        self.row1 = ttk.Frame(toolbar_area)
        self.row1.pack(fill=tk.X, pady=(0, 2))
        self.row2 = ttk.Frame(toolbar_area)
        self.row2.pack(fill=tk.X, pady=(0, 2))
        self.row3 = ttk.Frame(toolbar_area)
        self.row3.pack(fill=tk.X, pady=(0, 2))
        file_toolbar = self._create_toolbar_group(self.row0)
        
        self.file_toolbar = file_toolbar
        ttk.Button(file_toolbar, text="打开", command=self.open_dialog).pack(side=tk.LEFT)
        ttk.Button(file_toolbar, text="保存", command=self.save).pack(side=tk.LEFT, padx=(6, 0))
        ttk.Button(file_toolbar, text="另存为", command=self.save_as).pack(side=tk.LEFT, padx=(6, 12))
        self.file_label = ttk.Label(file_toolbar, textvariable=self.file_var, width=30)
        self.file_label.pack(side=tk.LEFT)

        output_toolbar = self._create_toolbar_group(self.row0)
        self.output_toolbar = output_toolbar

        ttk.Label(output_toolbar, text="输出").pack(side=tk.LEFT)
        self.output_combo = ttk.Combobox(
            output_toolbar,
            textvariable=self.output_port_var,
            width=24,
            state="readonly",
        )
        self.output_combo.pack(side=tk.LEFT, padx=(4, 4))
        self.output_combo.bind("<<ComboboxSelected>>", lambda _event: self._close_note_previewer())
        ttk.Button(output_toolbar, text="刷新", command=self.refresh_output_ports).pack(
            side=tk.LEFT, padx=(0, 12)
        )
        ttk.Checkbutton(
            output_toolbar,
            text="抬高静音 CC",
            variable=self.lift_mute_controllers_var,
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Checkbutton(
            output_toolbar,
            text="包含设置轨",
            variable=self.include_silent_control_tracks_var,
        ).pack(side=tk.LEFT)

        playback_toolbar = self._create_toolbar_group(self.row1)

        self.play_all_button = ttk.Button(playback_toolbar, text="播放全部", command=self.play_all)
        self.play_all_button.pack(side=tk.LEFT)
        self.play_track_button = ttk.Button(playback_toolbar, text="播放当前轨", command=self.play_current_track)
        self.play_track_button.pack(side=tk.LEFT, padx=(6, 0))
        self.stop_button = ttk.Button(playback_toolbar, text="停止", command=self.stop_playback, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, padx=(6, 12))

        ttk.Label(playback_toolbar, text="起始位置").pack(side=tk.LEFT)
        self.playback_start_entry = ttk.Entry(
            playback_toolbar,
            width=10,
            textvariable=self.playback_position_var,
        )
        self.playback_start_entry.pack(side=tk.LEFT, padx=(4, 4))
        self.playback_start_entry.bind("<Return>", lambda _event: self._on_playback_start_entry())
        self.playback_start_entry.bind("<FocusOut>", lambda _event: self._on_playback_start_entry())
        ttk.Label(playback_toolbar, textvariable=self.playback_time_var, width=10).pack(
            side=tk.LEFT, padx=(0, 4)
        )
        ttk.Button(playback_toolbar, text="归零", command=self.reset_playback_start).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        ttk.Label(playback_toolbar, text="\u97f3\u91cf %").pack(side=tk.LEFT)
        ttk.Spinbox(
            playback_toolbar,
            from_=25,
            to=500,
            increment=25,
            width=5,
            textvariable=self.playback_volume_var,
        ).pack(side=tk.LEFT, padx=(4, 12))
        ttk.Checkbutton(
            playback_toolbar,
            text="\u4fdd\u6301\u529b\u5ea6",
            variable=self.preserve_velocity_var,
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Checkbutton(
            playback_toolbar,
            text="节拍器",
            variable=self.metronome_enabled_var,
        ).pack(side=tk.LEFT)
        ttk.Label(playback_toolbar, text="节拍音量").pack(side=tk.LEFT, padx=(6, 0))
        ttk.Spinbox(
            playback_toolbar,
            from_=1,
            to=127,
            increment=5,
            width=4,
            textvariable=self.metronome_velocity_var,
        ).pack(side=tk.LEFT, padx=(4, 0))

        edit_toolbar = self._create_toolbar_group(self.row2)

        ttk.Label(edit_toolbar, text="移调").pack(side=tk.LEFT)
        ttk.Spinbox(edit_toolbar, from_=-24, to=24, width=5, textvariable=self.transpose_var).pack(
            side=tk.LEFT, padx=(4, 4)
        )
        ttk.Button(edit_toolbar, text="应用", command=self.transpose_current_track).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        ttk.Label(edit_toolbar, text="吸附/量化").pack(side=tk.LEFT)
        ttk.Combobox(
            edit_toolbar,
            values=SNAP_MODE_LABELS,
            width=18,
            state="readonly",
            textvariable=self.quantize_choice_var,
        ).pack(
            side=tk.LEFT, padx=(4, 4)
        )
        ttk.Button(edit_toolbar, text="应用", command=self.quantize_current_track).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        ttk.Label(edit_toolbar, text="时值").pack(side=tk.LEFT)
        note_value_labels = [label for label, _ in NOTE_VALUE_CHOICES]
        ttk.Combobox(
            edit_toolbar,
            values=note_value_labels,
            width=18,
            state="readonly",
            textvariable=self.duration_choice_var,
        ).pack(
            side=tk.LEFT, padx=(4, 0)
        )

        sound_toolbar = self._create_toolbar_group(self.row3)

        ttk.Label(sound_toolbar, text="BPM").pack(side=tk.LEFT)
        self.bpm_entry = ttk.Entry(sound_toolbar, width=7, textvariable=self.bpm_var)
        self.bpm_entry.pack(side=tk.LEFT, padx=(4, 4))
        self.bpm_entry.bind("<Return>", lambda _event: self.apply_bpm_change())
        ttk.Button(sound_toolbar, text="当前", command=self.apply_bpm_change).pack(
            side=tk.LEFT, padx=(0, 4)
        )
        ttk.Button(sound_toolbar, text="统一", command=self.apply_global_bpm_change).pack(
            side=tk.LEFT, padx=(0, 12)
        )

        ttk.Label(sound_toolbar, text="拍号").pack(side=tk.LEFT)
        self.time_signature_entry = ttk.Entry(
            sound_toolbar,
            width=6,
            textvariable=self.time_signature_var,
        )
        self.time_signature_entry.pack(side=tk.LEFT, padx=(4, 4))
        self.time_signature_entry.bind("<Return>", lambda _event: self.apply_time_signature_change())
        ttk.Button(
            sound_toolbar,
            text="当前位置",
            command=self.apply_time_signature_change,
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(sound_toolbar, text="通道").pack(side=tk.LEFT)
        self.program_channel_combo = ttk.Combobox(
            sound_toolbar,
            width=8,
            state="readonly",
            textvariable=self.program_channel_var,
        )
        self.program_channel_combo.pack(side=tk.LEFT, padx=(4, 4))
        self.program_channel_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self._on_program_channel_changed(),
        )

        ttk.Label(sound_toolbar, text="音色").pack(side=tk.LEFT)
        self.program_combo = ttk.Combobox(
            sound_toolbar,
            values=GM_PROGRAM_LABELS,
            width=26,
            state="readonly",
            textvariable=self.program_var,
        )
        self.program_combo.pack(side=tk.LEFT, padx=(4, 4))
        ttk.Button(sound_toolbar, text="当前位置", command=self.apply_program_at_current_position).pack(
            side=tk.LEFT, padx=(0, 4)
        )
        ttk.Button(sound_toolbar, text="整轨", command=self.apply_program_to_current_track).pack(
            side=tk.LEFT, padx=(0, 0)
        )

        # 1. 缩放和参考轨 -> 移到第 2 行 (row1，接在播放控制后面)
        zoom_toolbar = self._create_toolbar_group(self.row1)
        ttk.Label(zoom_toolbar, text="缩放").pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(zoom_toolbar, text="+", width=3, command=self.zoom_in).pack(side=tk.LEFT)
        ttk.Button(zoom_toolbar, text="-", width=3, command=self.zoom_out).pack(side=tk.LEFT, padx=(4, 12))
        ttk.Checkbutton(
            zoom_toolbar,
            text="参考轨",
            variable=self.show_reference_tracks_var,
            command=self._draw_piano_roll,
        ).pack(side=tk.LEFT, padx=(0, 12))
        # 2. 力度 -> 移到第 3 行 (row2，接在编辑控制后面)
        velocity_toolbar = self._create_toolbar_group(self.row2)
        ttk.Label(velocity_toolbar, text="力度").pack(side=tk.LEFT)
        ttk.Spinbox(velocity_toolbar, from_=1, to=127, width=5, textvariable=self.velocity_var).pack(
            side=tk.LEFT, padx=(4, 12)
        )
        # 3. 编辑区 -> 留在第 4 行 (row3，接在声音控制后面)
        lane_toolbar = self._create_toolbar_group(self.row3)
        ttk.Label(lane_toolbar, text="编辑区").pack(side=tk.LEFT, padx=(0, 4))
        self.controller_lane_combo = ttk.Combobox(
            lane_toolbar,
            values=CONTROLLER_LANE_LABELS,
            width=12,
            state="readonly",
            textvariable=self.controller_lane_var,
        )
        self.controller_lane_combo.pack(side=tk.LEFT, padx=(0, 12))
        self.controller_lane_combo.bind(
            "<<ComboboxSelected>>",
            lambda _event: self._on_controller_lane_changed(),
        )

        loop_toolbar = self._create_toolbar_group(self.row2)
        ttk.Checkbutton(
            loop_toolbar,
            text="循环",
            variable=self.loop_enabled_var,
            command=self._draw_piano_roll,
        ).pack(side=tk.LEFT)
        ttk.Label(loop_toolbar, text="起").pack(side=tk.LEFT, padx=(6, 0))
        self.loop_start_entry = ttk.Entry(loop_toolbar, width=9, textvariable=self.loop_start_var)
        self.loop_start_entry.pack(side=tk.LEFT, padx=(3, 3))
        self.loop_start_entry.bind("<Return>", lambda _event: self._normalize_loop_entries())
        self.loop_start_entry.bind("<FocusOut>", lambda _event: self._normalize_loop_entries(show_error=False))
        ttk.Button(loop_toolbar, text="设起", command=self.set_loop_start_from_playhead).pack(
            side=tk.LEFT, padx=(0, 4)
        )
        ttk.Label(loop_toolbar, text="终").pack(side=tk.LEFT)
        self.loop_end_entry = ttk.Entry(loop_toolbar, width=9, textvariable=self.loop_end_var)
        self.loop_end_entry.pack(side=tk.LEFT, padx=(3, 3))
        self.loop_end_entry.bind("<Return>", lambda _event: self._normalize_loop_entries())
        self.loop_end_entry.bind("<FocusOut>", lambda _event: self._normalize_loop_entries(show_error=False))
        ttk.Button(loop_toolbar, text="设终", command=self.set_loop_end_from_playhead).pack(
            side=tk.LEFT, padx=(0, 0)
        )

        toolbar_area.bind("<Configure>", self._on_toolbar_area_configure)
        self.root.after_idle(self._relayout_toolbars)

        self.refresh_output_ports(show_status=False)
        # 恢复主面板的下边距，让整体更协调
        main_pane = ttk.PanedWindow(container, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))
        left_panel = ttk.Frame(main_pane, width=500)
        main_pane.add(left_panel, weight=0)
        # 将状态栏直接打包在左侧面板的最底部
        status = ttk.Label(left_panel, textvariable=self.status_var, anchor=tk.W, padding=(0, 4, 0, 0))
        status.pack(side=tk.BOTTOM, fill=tk.X, pady=(4, 0))

        ttk.Label(left_panel, text="轨道").pack(anchor=tk.W)
        self.track_tree = ttk.Treeview(
            left_panel,
            columns=("index", "color", "mute", "solo", "name", "volume", "pan", "messages", "notes"),
            show="headings",
            height=12,
            selectmode="browse",
        )
        for column, title, width in (
            ("index", "序号", 42),
            ("color", "色", 28),
            ("mute", "M", 30),
            ("solo", "S", 30),
            ("name", "名称", 88),
            ("volume", "音量", 54),
            ("pan", "声像", 54),
            ("messages", "消息", 52),
            ("notes", "音符", 46),
        ):
            self.track_tree.heading(column, text=title)
            anchor = tk.CENTER if column in {"index", "color", "mute", "solo", "volume", "pan", "messages", "notes"} else tk.W
            self.track_tree.column(column, width=width, anchor=anchor, stretch=column == "name")
        self.track_tree.tag_configure("muted", foreground="#9ca3af")
        self.track_tree.tag_configure("soloed", foreground="#92400e")
        self.track_tree.pack(fill=tk.BOTH, expand=False, pady=(4, 8))
        self.track_tree.bind("<Button-1>", self._on_track_tree_click)
        self.track_tree.bind("<<TreeviewSelect>>", self._on_track_selected)

        track_control = ttk.Frame(left_panel)
        track_control.pack(fill=tk.X, pady=(0, 8))
        self.track_mute_check = ttk.Checkbutton(
            track_control,
            text="静音 M",
            variable=self.track_mute_var,
            command=self._apply_selected_track_mute,
        )
        self.track_mute_check.pack(side=tk.LEFT)
        self.track_solo_check = ttk.Checkbutton(
            track_control,
            text="独奏 S",
            variable=self.track_solo_var,
            command=self._apply_selected_track_solo,
        )
        self.track_solo_check.pack(side=tk.LEFT, padx=(8, 10))
        ttk.Label(track_control, text="音量").pack(side=tk.LEFT)
        self.track_volume_spin = ttk.Spinbox(
            track_control,
            from_=0,
            to=200,
            increment=5,
            width=5,
            textvariable=self.track_volume_var,
            command=self._apply_selected_track_volume,
        )
        self.track_volume_spin.pack(side=tk.LEFT, padx=(4, 4))
        self.track_volume_spin.bind("<Return>", self._apply_selected_track_volume)
        self.track_volume_spin.bind("<FocusOut>", self._apply_selected_track_volume)
        ttk.Label(track_control, text="%").pack(side=tk.LEFT)
        ttk.Button(track_control, text="重置", command=self.reset_selected_track_volume).pack(
            side=tk.LEFT, padx=(8, 0)
        )

        track_pan_control = ttk.Frame(left_panel)
        track_pan_control.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(track_pan_control, text="声像").pack(side=tk.LEFT)
        self.track_pan_spin = ttk.Spinbox(
            track_pan_control,
            from_=-64,
            to=63,
            increment=1,
            width=5,
            textvariable=self.track_pan_var,
            command=self._apply_selected_track_pan,
        )
        self.track_pan_spin.pack(side=tk.LEFT, padx=(4, 4))
        self.track_pan_spin.bind("<Return>", self._apply_selected_track_pan)
        self.track_pan_spin.bind("<FocusOut>", self._apply_selected_track_pan)
        ttk.Label(track_pan_control, text="L -64  C 0  R 63").pack(side=tk.LEFT, padx=(2, 8))
        self.track_pan_center_button = ttk.Button(
            track_pan_control,
            text="居中",
            command=self.center_selected_track_pan,
        )
        self.track_pan_center_button.pack(
            side=tk.LEFT
        )
        self.track_color_button = ttk.Button(
            track_pan_control,
            text="改颜色",
            command=self.choose_selected_track_color,
        )
        self.track_color_button.pack(side=tk.LEFT, padx=(8, 0))
        self._set_track_mixer_controls_enabled(False)

        note_property = ttk.LabelFrame(left_panel, text="音符属性", padding=(6, 4))
        note_property.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(note_property, textvariable=self.note_property_status_var).grid(
            row=0,
            column=0,
            columnspan=4,
            sticky="w",
            pady=(0, 4),
        )

        ttk.Label(note_property, text="起点").grid(row=1, column=0, sticky="w")
        self.note_start_entry = ttk.Entry(
            note_property,
            width=11,
            textvariable=self.note_property_start_var,
        )
        self.note_start_entry.grid(row=1, column=1, sticky="ew", padx=(4, 8))

        ttk.Label(note_property, text="长度").grid(row=1, column=2, sticky="w")
        self.note_duration_entry = ttk.Entry(
            note_property,
            width=9,
            textvariable=self.note_property_duration_var,
        )
        self.note_duration_entry.grid(row=1, column=3, sticky="ew", padx=(4, 0))

        ttk.Label(note_property, textvariable=self.note_property_duration_label_var).grid(
            row=2,
            column=1,
            columnspan=3,
            sticky="w",
            pady=(2, 4),
        )

        ttk.Label(note_property, text="音高").grid(row=3, column=0, sticky="w")
        self.note_pitch_entry = ttk.Entry(
            note_property,
            width=11,
            textvariable=self.note_property_pitch_var,
        )
        self.note_pitch_entry.grid(row=3, column=1, sticky="ew", padx=(4, 8))

        ttk.Label(note_property, text="力度").grid(row=3, column=2, sticky="w")
        self.note_velocity_spin = ttk.Spinbox(
            note_property,
            from_=1,
            to=127,
            width=6,
            textvariable=self.note_property_velocity_var,
        )
        self.note_velocity_spin.grid(row=3, column=3, sticky="ew", padx=(4, 0))

        ttk.Label(note_property, text="通道").grid(row=4, column=0, sticky="w", pady=(4, 0))
        self.note_channel_spin = ttk.Spinbox(
            note_property,
            from_=1,
            to=16,
            width=6,
            textvariable=self.note_property_channel_var,
        )
        self.note_channel_spin.grid(row=4, column=1, sticky="ew", padx=(4, 8), pady=(4, 0))

        self.note_apply_button = ttk.Button(
            note_property,
            text="应用",
            command=self.apply_note_properties,
        )
        self.note_apply_button.grid(row=4, column=2, columnspan=2, sticky="ew", pady=(4, 0))
        for widget in (
            self.note_start_entry,
            self.note_duration_entry,
            self.note_pitch_entry,
            self.note_velocity_spin,
            self.note_channel_spin,
        ):
            widget.bind("<Return>", lambda _event: self.apply_note_properties())
        note_property.columnconfigure(1, weight=1)
        note_property.columnconfigure(3, weight=1)
        self._set_note_property_controls_enabled(False)

        ttk.Label(left_panel, text="消息").pack(anchor=tk.W)
        
        # 创建一个专属容器来包裹消息列表和滚动条
        msg_frame = ttk.Frame(left_panel)
        msg_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        
        self.message_tree = ttk.Treeview(
            msg_frame,
            columns=("index", "position", "time", "type", "data"),
            show="headings",
            height=8,
        )
        
        # 创建并绑定垂直滚动条
        msg_scroll = ttk.Scrollbar(msg_frame, orient=tk.VERTICAL, command=self.message_tree.yview)
        self.message_tree.configure(yscrollcommand=msg_scroll.set)
        
        msg_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.message_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        for column, title, width in (
            ("index", "序号", 42),
            ("position", "位置", 78),
            ("time", "时间", 82),
            ("type", "类型", 84),
            ("data", "数据", 120),
        ):
            self.message_tree.heading(column, text=title)
            self.message_tree.column(column, width=width, anchor=tk.W, stretch=column == "data")

        right_panel = ttk.Frame(main_pane)
        main_pane.add(right_panel, weight=1)

        right_panel.rowconfigure(0, weight=1)
        right_panel.columnconfigure(0, weight=1)
        canvas_frame = ttk.Frame(right_panel)
        canvas_frame.grid(row=0, column=0, sticky="nsew")

        self.canvas = tk.Canvas(
            canvas_frame,
            bg="#fbfbfb",
            highlightthickness=1,
            highlightbackground="#d4d4d4",
            takefocus=True,
        )
        self.x_scroll = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self._on_x_scrollbar)
        self.y_scroll = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self._on_y_scrollbar)
        self.canvas.configure(xscrollcommand=self.x_scroll.set, yscrollcommand=self.y_scroll.set)
        self.overview_canvas = tk.Canvas(
            canvas_frame,
            height=OVERVIEW_HEIGHT,
            bg="#f8fafc",
            highlightthickness=1,
            highlightbackground="#cbd5e1",
            cursor="hand2",
        )

        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.y_scroll.grid(row=0, column=1, sticky="ns")
        self.overview_canvas.grid(row=1, column=0, sticky="ew", pady=(3, 2))
        self.x_scroll.grid(row=2, column=0, sticky="ew")
        canvas_frame.rowconfigure(0, weight=1)
        canvas_frame.columnconfigure(0, weight=1)


        self.canvas.bind("<ButtonPress-1>", self._on_canvas_press)
        self.canvas.bind("<B1-Motion>", self._on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_canvas_release)
        self.canvas.bind("<Double-Button-1>", self._on_canvas_double_click)
        self.canvas.bind("<Button-3>", self._on_canvas_right_click)
        self.canvas.bind("<Motion>", self._on_canvas_motion)
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.overview_canvas.bind("<Configure>", lambda _event: self._redraw_overview())
        self.overview_canvas.bind("<ButtonPress-1>", self._on_overview_press)
        self.overview_canvas.bind("<B1-Motion>", self._on_overview_drag)
        self.overview_canvas.bind("<ButtonRelease-1>", self._on_overview_release)

        self.canvas.bind("<space>", self._on_play_all_shortcut)
        self.canvas.bind("<Control-space>", self._on_play_current_track_shortcut)
        self.canvas.bind("m", self._on_mute_shortcut)
        self.canvas.bind("M", self._on_mute_shortcut)

    def _create_toolbar_group(self, parent: ttk.Frame) -> ttk.Frame:
        group = ttk.Frame(parent, padding=(0, 0, 10, 0))
        group.pack(side=tk.LEFT)
        return group
    def _on_toolbar_area_configure(self, _event: tk.Event) -> None:
        if getattr(self, "_toolbar_layout_after_id", None):
            return
        self._toolbar_layout_after_id = self.root.after_idle(self._relayout_toolbars)
    def _relayout_toolbars(self) -> None:
        self._toolbar_layout_after_id = None
        if not hasattr(self, "toolbar_area"):
            return
        width = max(1, self.toolbar_area.winfo_width())
        self._resize_file_path_label(width)

    def _resize_file_path_label(self, toolbar_width: int) -> bool:
        if not all(
            hasattr(self, name)
            for name in ("file_label", "file_toolbar", "output_toolbar")
        ):
            return False

        current_chars = max(1, int(self.file_label.cget("width") or 30))
        label_width = max(1, self.file_label.winfo_reqwidth())
        char_width = max(6.0, label_width / current_chars)
        file_base_width = max(0, self.file_toolbar.winfo_reqwidth() - label_width)
        output_width = self.output_toolbar.winfo_reqwidth()
        reserved_gap = 32
        available = toolbar_width - file_base_width - output_width - reserved_gap
        target_chars = int(available / char_width)
        target_chars = max(30, min(100, target_chars))

        if target_chars != current_chars:
            self.file_label.configure(width=target_chars)
            return True
        return False

    def _build_menu(self) -> None:
        menu = tk.Menu(self.root)
        file_menu = tk.Menu(menu, tearoff=False)
        file_menu.add_command(label="打开...", command=self.open_dialog, accelerator="Ctrl+O")
        file_menu.add_command(label="保存", command=self.save, accelerator="Ctrl+S")
        file_menu.add_command(label="另存为...", command=self.save_as, accelerator="Ctrl+Shift+S")
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.close)
        menu.add_cascade(label="文件", menu=file_menu)

        playback_menu = tk.Menu(menu, tearoff=False)
        playback_menu.add_command(label="播放/暂停全部", command=self.toggle_play_all, accelerator="Space")
        playback_menu.add_command(label="播放/暂停当前轨", command=self.toggle_current_track, accelerator="Ctrl+Space")
        playback_menu.add_command(label="停止", command=self.stop_playback, accelerator="Esc")
        playback_menu.add_separator()
        playback_menu.add_checkbutton(
            label="循环播放",
            variable=self.loop_enabled_var,
            command=self._draw_piano_roll,
        )
        playback_menu.add_checkbutton(label="节拍器", variable=self.metronome_enabled_var)
        playback_menu.add_command(label="播放报告", command=self.show_playback_report)
        menu.add_cascade(label="播放", menu=playback_menu)

        edit_menu = tk.Menu(menu, tearoff=False)
        edit_menu.add_command(label="撤回", command=self.undo, accelerator="Ctrl+Z")
        edit_menu.add_command(label="重做", command=self.redo, accelerator="Ctrl+Y")
        edit_menu.add_separator()
        edit_menu.add_command(label="剪切音符", command=self.cut_selected_notes, accelerator="Ctrl+X")
        edit_menu.add_command(label="复制音符", command=self.copy_selected_notes, accelerator="Ctrl+C")
        edit_menu.add_command(label="粘贴音符", command=self.paste_notes, accelerator="Ctrl+V")
        edit_menu.add_separator()
        edit_menu.add_command(label="全选音符", command=self.select_all_notes, accelerator="Ctrl+A")
        edit_menu.add_separator()
        edit_menu.add_command(label="分割音符", command=self._split_notes_at_playhead, accelerator="S")
        edit_menu.add_command(label="删除音符", command=self.delete_selected_note, accelerator="Delete")
        edit_menu.add_command(label="放大", command=self.zoom_in, accelerator="Ctrl++")
        edit_menu.add_command(label="缩小", command=self.zoom_out, accelerator="Ctrl+-")
        menu.add_cascade(label="编辑", menu=edit_menu)

        self.root.config(menu=menu)

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-o>", lambda _event: self.open_dialog())
        self.root.bind("<Control-s>", lambda _event: self.save())
        self.root.bind("<Control-Shift-S>", lambda _event: self.save_as())
        self.root.bind("<Control-z>", self._on_undo_shortcut)
        self.root.bind("<Control-Z>", self._on_undo_shortcut)
        self.root.bind("<Control-y>", lambda _event: self.redo())
        self.root.bind("<Control-Y>", lambda _event: self.redo())
        self.root.bind("<Control-Shift-z>", lambda _event: self.redo())
        self.root.bind("<Control-Shift-Z>", lambda _event: self.redo())
        self.root.bind("<Control-x>", lambda _event: self.cut_selected_notes())
        self.root.bind("<Control-X>", lambda _event: self.cut_selected_notes())
        self.root.bind("<Control-c>", self._on_copy_shortcut)
        self.root.bind("<Control-C>", self._on_copy_shortcut)
        self.root.bind("<Control-v>", self._on_paste_shortcut)
        self.root.bind("<Control-V>", self._on_paste_shortcut)
        self.root.bind("<Control-a>", self._on_select_all_shortcut)
        self.root.bind("<Control-A>", self._on_select_all_shortcut)
        self.root.bind("m", self._on_mute_shortcut)
        self.root.bind("M", self._on_mute_shortcut)
        self.root.bind("s", lambda _event: self._split_notes_at_playhead())
        self.root.bind("S", lambda _event: self._split_notes_at_playhead())
        self.root.bind("<Delete>", lambda _event: self.delete_selected_note())
        self.root.bind("<space>", self._on_play_all_shortcut)
        self.root.bind("<Control-space>", self._on_play_current_track_shortcut)
        self.root.bind("<Escape>", lambda _event: self.stop_playback())
        self.root.bind("<Control-plus>", lambda _event: self.zoom_in())
        self.root.bind("<Control-minus>", lambda _event: self.zoom_out())
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.track_tree.bind("<space>", self._on_play_all_shortcut)
        self.track_tree.bind("<Control-space>", self._on_play_current_track_shortcut)
        self.message_tree.bind("<space>", self._on_play_all_shortcut)
        self.message_tree.bind("<Control-space>", self._on_play_current_track_shortcut)

        # 覆盖 Checkbutton 和 Button 的 <space> 绑定，防止它们吃掉空格事件
        self.root.bind_class("TCheckbutton", "<space>", self._on_play_all_shortcut)
        self.root.bind_class("TCheckbutton", "<Control-space>", self._on_play_current_track_shortcut)
        self.root.bind_class("TButton", "<space>", self._on_play_all_shortcut)
        self.root.bind_class("TButton", "<Control-space>", self._on_play_current_track_shortcut)

    def _shortcut_should_ignore_widget(self, widget: tk.Widget) -> bool:
        return widget.winfo_class() in {
            "Entry",
            "TEntry",
            "Text",
            "Spinbox",
            "TSpinbox",
            "TCombobox",
        }

    def _on_play_all_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.toggle_play_all()
        return "break"

    def _on_play_current_track_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.toggle_current_track()
        return "break"

    def _on_undo_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.undo()
        return "break"

    def _on_copy_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.copy_selected_notes()
        return "break"

    def _on_paste_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.paste_notes()
        return "break"

    def _on_select_all_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.select_all_notes()
        return "break"

    def _on_mute_shortcut(self, event: tk.Event) -> str | None:
        if self._shortcut_should_ignore_widget(event.widget):
            return None
        self.toggle_selected_notes_mute()
        return "break"

    def _valid_selected_note_indexes(self) -> set[int]:
        return {index for index in self.selected_note_indexes if 0 <= index < len(self.notes)}

    def _set_note_selection(
        self,
        indexes: set[int] | list[int] | tuple[int, ...],
        primary: int | None = None,
    ) -> None:
        valid = sorted(index for index in set(indexes) if 0 <= index < len(self.notes))
        self.selected_note_indexes = set(valid)
        if primary is not None and primary in self.selected_note_indexes:
            self.selected_note_index = primary
        elif valid:
            self.selected_note_index = valid[-1]
        else:
            self.selected_note_index = None
        self._refresh_note_property_panel()

    def _set_note_property_controls_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for name in (
            "note_start_entry",
            "note_duration_entry",
            "note_pitch_entry",
            "note_velocity_spin",
            "note_channel_spin",
            "note_apply_button",
        ):
            if hasattr(self, name):
                getattr(self, name).configure(state=state)

    def _format_note_duration(self, ticks: int) -> str:
        ticks = max(1, int(ticks))
        for label, fraction in NOTE_VALUE_CHOICES:
            value = max(1, round(self._ticks_per_beat() * fraction.numerator / fraction.denominator))
            if value == ticks:
                return f"{label} / {ticks} tick"

        beats = ticks / self._ticks_per_beat()
        if abs(beats - round(beats)) < 0.001:
            beat_text = str(int(round(beats)))
        else:
            beat_text = f"{beats:.3f}".rstrip("0").rstrip(".")
        return f"{beat_text} 拍 / {ticks} tick"

    def _parse_duration_input(self, value: str) -> int | None:
        text = value.strip()
        if not text:
            return None

        first_token = text.replace("，", " ").replace(",", " ").split()[0]
        if first_token.lower().endswith("tick"):
            first_token = first_token[:-4]
        if first_token.isdigit():
            return max(1, int(first_token))

        try:
            fraction = Fraction(first_token)
        except (ValueError, ZeroDivisionError):
            return None
        if fraction <= 0:
            return None
        return max(1, round(self._ticks_per_beat() * 4 * fraction.numerator / fraction.denominator))

    def _parse_pitch_input(self, value: str) -> int | None:
        text = value.strip()
        if not text:
            return None

        first_token = text.replace("/", " ").split()[0]
        if first_token.isdigit():
            pitch = int(first_token)
            return pitch if 0 <= pitch <= 127 else None

        match = re.fullmatch(r"([A-Ga-g])([#bB]?)(-?\d+)", first_token)
        if not match:
            return None

        note_name, accidental, octave_text = match.groups()
        semitone = {
            "C": 0,
            "D": 2,
            "E": 4,
            "F": 5,
            "G": 7,
            "A": 9,
            "B": 11,
        }[note_name.upper()]
        if accidental == "#":
            semitone += 1
        elif accidental in {"b", "B"}:
            semitone -= 1

        octave = int(octave_text)
        pitch = (octave + 1) * 12 + semitone
        return pitch if 0 <= pitch <= 127 else None

    def _same_value_or_mixed(self, values: list[object], formatter) -> str:
        if not values:
            return ""
        first = values[0]
        if all(value == first for value in values):
            return formatter(first)
        return "混合"

    def _refresh_note_property_panel(self) -> None:
        if not hasattr(self, "note_property_status_var"):
            return

        indexes = sorted(self._valid_selected_note_indexes())
        index = self.selected_note_index
        if index is None or index not in indexes or not 0 <= index < len(self.notes):
            self.note_property_status_var.set("未选中音符")
            self.note_property_start_var.set("")
            self.note_property_duration_var.set("")
            self.note_property_duration_label_var.set("")
            self.note_property_pitch_var.set("")
            self.note_property_velocity_var.set("80")
            self.note_property_channel_var.set("1")
            self._note_property_snapshot = None
            self._set_note_property_controls_enabled(False)
            return

        note = self.notes[index]
        if len(indexes) > 1:
            self.note_property_status_var.set(f"多选 {len(indexes)} 个：改过的字段会批量应用")
        else:
            self.note_property_status_var.set(f"音符 #{index + 1} / {len(self.notes)}")

        selected_notes = [self.notes[item] for item in indexes]
        anchor_start = min(item.start for item in selected_notes)
        start_text = self._format_tick_position(anchor_start if len(indexes) > 1 else note.start)
        duration_text = self._same_value_or_mixed(
            [item.duration for item in selected_notes],
            lambda value: str(value),
        )
        pitch_text = self._same_value_or_mixed(
            [item.note for item in selected_notes],
            lambda value: f"{value} {self._pitch_name(int(value))}",
        )
        velocity_text = self._same_value_or_mixed(
            [item.velocity for item in selected_notes],
            lambda value: str(value),
        )
        channel_text = self._same_value_or_mixed(
            [item.channel + 1 for item in selected_notes],
            lambda value: str(value),
        )

        self.note_property_start_var.set(start_text)
        self.note_property_duration_var.set(duration_text)
        if duration_text == "混合":
            self.note_property_duration_label_var.set("混合长度：留空/不改会保持原样")
        else:
            self.note_property_duration_label_var.set(self._format_note_duration(int(duration_text)))
        self.note_property_pitch_var.set(pitch_text)
        self.note_property_velocity_var.set(velocity_text)
        self.note_property_channel_var.set(channel_text)
        self._note_property_snapshot = {
            "indexes": tuple(indexes),
            "start": start_text,
            "duration": duration_text,
            "pitch": pitch_text,
            "velocity": velocity_text,
            "channel": channel_text,
            "multi": len(indexes) > 1,
        }
        self._set_note_property_controls_enabled(True)

    def apply_note_properties(self) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = sorted(self._valid_selected_note_indexes())
        if not indexes:
            self._set_status_and_log("请先选中音符")
            return

        snapshot_info = self._note_property_snapshot or {}
        multi = len(indexes) > 1

        def text_value(var) -> str:
            try:
                return str(var.get()).strip()
            except tk.TclError:
                return ""

        def field_changed(field: str, current: str) -> bool:
            if not multi:
                return True
            return current != str(snapshot_info.get(field, "")).strip()

        start_text = text_value(self.note_property_start_var)
        duration_text = text_value(self.note_property_duration_var)
        pitch_text = text_value(self.note_property_pitch_var)
        velocity_text = text_value(self.note_property_velocity_var)
        channel_text = text_value(self.note_property_channel_var)

        start_changed = field_changed("start", start_text)
        duration_changed = field_changed("duration", duration_text)
        pitch_changed = field_changed("pitch", pitch_text)
        velocity_changed = field_changed("velocity", velocity_text)
        channel_changed = field_changed("channel", channel_text)
        if multi and not any(
            (start_changed, duration_changed, pitch_changed, velocity_changed, channel_changed)
        ):
            self._set_status_and_log("没有要批量修改的字段")
            self._refresh_note_property_panel()
            return

        start = self._parse_tick_position(start_text) if start_changed else None
        duration = self._parse_duration_input(duration_text) if duration_changed else None
        pitch = self._parse_pitch_input(pitch_text) if pitch_changed else None
        try:
            velocity = int(velocity_text) if velocity_changed else None
        except ValueError:
            velocity = None
        try:
            channel = int(channel_text) if channel_changed else None
        except ValueError:
            channel = None

        if start_changed and start is None:
            messagebox.showerror("音符属性无效", "起点请输入 tick 或小节位置，例如 3.2.000。")
            self._refresh_note_property_panel()
            return
        if duration_changed and duration is None:
            messagebox.showerror("音符属性无效", "长度请输入 tick 或音符比例，例如 120 或 1/8。")
            self._refresh_note_property_panel()
            return
        if pitch_changed and pitch is None:
            messagebox.showerror("音符属性无效", "音高请输入 0-127 或音名，例如 60、C4、F#3。")
            self._refresh_note_property_panel()
            return
        if velocity_changed and (velocity is None or not 1 <= velocity <= 127):
            messagebox.showerror("音符属性无效", "力度需要在 1 到 127 之间。")
            self._refresh_note_property_panel()
            return
        if channel_changed and (channel is None or not 1 <= channel <= 16):
            messagebox.showerror("音符属性无效", "通道需要在 1 到 16 之间。")
            self._refresh_note_property_panel()
            return

        before = {
            item: (
                self.notes[item].start,
                self.notes[item].end,
                self.notes[item].note,
                self.notes[item].velocity,
                self.notes[item].channel,
            )
            for item in indexes
            if 0 <= item < len(self.notes)
        }
        if not before:
            self._set_status_and_log("请先选中音符")
            return

        snapshot = self._capture_undo_snapshot(
            "批量编辑音符属性" if multi else "编辑音符属性"
        )
        if start_changed:
            target_start = max(0, int(start))
            anchor_start = min(self.notes[item].start for item in before)
            delta = target_start - anchor_start
            for item in before:
                self.notes[item].start = max(0, self.notes[item].start + delta)
                self.notes[item].end = max(self.notes[item].start + 1, self.notes[item].end + delta)
        if duration_changed:
            duration = max(1, int(duration))
            for item in before:
                self.notes[item].end = self.notes[item].start + duration
        if pitch_changed:
            for item in before:
                self.notes[item].note = int(pitch)
        if velocity_changed:
            for item in before:
                self.notes[item].velocity = int(velocity)
        if channel_changed:
            for item in before:
                self.notes[item].channel = int(channel) - 1

        changed = any(
            before[item]
            != (
                self.notes[item].start,
                self.notes[item].end,
                self.notes[item].note,
                self.notes[item].velocity,
                self.notes[item].channel,
            )
            for item in before
        )
        if not changed:
            self._set_status_and_log("音符属性没有变化")
            self._refresh_note_property_panel()
            return

        self._append_undo_snapshot(snapshot)
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        changed_fields = [
            label
            for label, enabled in (
                ("起点", start_changed),
                ("长度", duration_changed),
                ("音高", pitch_changed),
                ("力度", velocity_changed),
                ("通道", channel_changed),
            )
            if enabled
        ]
        self._set_status_and_log(
            f"已更新 {len(before)} 个音符：{', '.join(changed_fields)}"
        )

    def _event_has_ctrl(self, event: tk.Event) -> bool:
        return bool(getattr(event, "state", 0) & 0x0004)

    def _event_has_shift(self, event: tk.Event) -> bool:
        return bool(getattr(event, "state", 0) & 0x0001)

    def _capture_undo_snapshot(
        self,
        description: str,
        *,
        commit_pending: bool = True,
    ) -> dict[str, object] | None:
        if not self.editor:
            return None

        if commit_pending and self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        return {
            "description": description,
            "midi": copy.deepcopy(self.editor.midi),
            "muted_signatures": copy.deepcopy(
                getattr(self.editor, "_muted_signatures", {})
            ),
            "track_index": self.track_index,
            "selected_note_index": self.selected_note_index,
            "selected_note_indexes": tuple(sorted(self._valid_selected_note_indexes())),
            "playhead_tick": self.playhead_tick,
            "dirty": self.dirty,
        }

    def _push_undo_snapshot(self, description: str) -> None:
        snapshot = self._capture_undo_snapshot(description)
        if snapshot is not None:
            self._append_undo_snapshot(snapshot)

    def _append_undo_snapshot(self, snapshot: dict[str, object] | None) -> None:
        if snapshot is None:
            return
        self.undo_stack.append(snapshot)
        self.redo_stack.clear()
        overflow = len(self.undo_stack) - self.max_undo_steps
        if overflow > 0:
            del self.undo_stack[:overflow]

    def undo(self) -> None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件")
            return
        if not self.undo_stack:
            self._set_status_and_log("没有可以撤回的操作")
            return

        self.stop_playback(update_status=False)
        current_snapshot = self._capture_undo_snapshot(
            f"重做：{self.undo_stack[-1].get('description', '')}"
        )
        snapshot = self.undo_stack.pop()
        if current_snapshot is not None:
            self.redo_stack.append(current_snapshot)
        self._restore_snapshot(snapshot)
        self._sync_playback_position_display(self.playhead_tick)
        self._refresh_bpm_display(tick=self.playhead_tick, force=True)
        self._refresh_time_signature_display(tick=self.playhead_tick, force=True)
        self._move_playhead(self.playhead_tick)
        self._set_status_and_log(f"已撤回：{snapshot.get('description', '上一步操作')}")

    def redo(self) -> None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件")
            return
        if not self.redo_stack:
            self._set_status_and_log("没有可以重做的操作")
            return

        self.stop_playback(update_status=False)
        current_snapshot = self._capture_undo_snapshot(
            f"撤回：{self.redo_stack[-1].get('description', '')}"
        )
        snapshot = self.redo_stack.pop()
        if current_snapshot is not None:
            self.undo_stack.append(current_snapshot)
        self._restore_snapshot(snapshot)
        self._sync_playback_position_display(self.playhead_tick)
        self._refresh_bpm_display(tick=self.playhead_tick, force=True)
        self._refresh_time_signature_display(tick=self.playhead_tick, force=True)
        self._move_playhead(self.playhead_tick)
        self._set_status_and_log(f"已重做：{snapshot.get('description', '上一步操作')}")

    def _restore_snapshot(self, snapshot: dict[str, object]) -> None:
        self.editor.midi = copy.deepcopy(snapshot["midi"])
        self.editor._muted_signatures = copy.deepcopy(
            snapshot.get("muted_signatures", {})
        )
        self.track_dirty = False
        self.dirty = bool(snapshot.get("dirty", True))
        self.playhead_tick = max(0, int(snapshot.get("playhead_tick", 0)))
        self.drag_state = None
        self._invalidate_note_view_index()
        self._invalidate_reference_note_cache()
        self._invalidate_meta_cache()
        self._invalidate_timing_cache()

        target_track = snapshot.get("track_index")
        selected_note = snapshot.get("selected_note_index")
        selected_notes = snapshot.get("selected_note_indexes", ())

        self.track_index = None
        self.notes = []
        self._set_note_selection(set())
        self._refresh_tracks()

        if (
            isinstance(target_track, int)
            and 0 <= target_track < len(self.editor.midi.tracks)
            and self.track_tree.exists(str(target_track))
        ):
            self.track_tree.selection_set(str(target_track))
            self.track_tree.focus(str(target_track))
            self._load_track(target_track)
            if isinstance(selected_notes, tuple):
                self._set_note_selection(list(selected_notes), selected_note if isinstance(selected_note, int) else None)
            elif isinstance(selected_note, int) and 0 <= selected_note < len(self.notes):
                self._set_note_selection([selected_note], selected_note)
            self._draw_piano_roll()
        else:
            self._draw_empty_canvas()
            self._refresh_messages()
            self._refresh_program_controls()

    def refresh_output_ports(self, show_status: bool = True) -> None:
        ports = list_output_ports()
        values = [DEFAULT_OUTPUT_LABEL, *ports]
        self.output_combo.configure(values=values)

        if self.output_port_var.get() not in values:
            self.output_port_var.set(DEFAULT_OUTPUT_LABEL)
            self._close_note_previewer()

        if show_status:
            self._set_status_and_log(f"找到 {len(ports)} 个 MIDI 输出端口")

    def _selected_output_name(self) -> str | None:
        selected_output = self.output_port_var.get()
        return None if selected_output == DEFAULT_OUTPUT_LABEL else selected_output

    def _close_note_previewer(self) -> None:
        if hasattr(self, "note_previewer"):
            self.note_previewer.close()
        self.note_previewer = MidiNotePreviewer()

    def _preview_note_sound(
        self,
        pitch: int,
        channel: int,
        velocity: int,
        tick: int | None = None,
        program: int | None = None,
        show_status: bool = False,
    ) -> None:
        if not hasattr(self, "note_previewer"):
            self.note_previewer = MidiNotePreviewer()

        channel = max(0, min(15, int(channel)))
        velocity = max(0, min(127, int(velocity)))
        if velocity <= 0:
            return
        tick = self.playhead_tick if tick is None else max(0, int(tick))
        if program is None and self.editor and self.track_index is not None:
            program = self._program_at_tick(self.track_index, channel, tick)

        def done(error: Exception) -> None:
            try:
                self.root.after(
                    0,
                    self.status_var.set,
                    f"预览失败：{error}",
                )
            except tk.TclError:
                pass

        self.note_previewer.preview(
            self._selected_output_name(),
            note=pitch,
            channel=channel,
            velocity=velocity,
            program=program,
            pan=self._track_pan_cc(self.track_index) if self.track_index is not None else 64,
            volume_percent=self._get_playback_volume_percent(),
            scale_note_velocity=not self.preserve_velocity_var.get(),
            done_callback=done,
        )
        if show_status:
            self._set_status_and_log(
                f"预览：{self._pitch_name(pitch)} / Ch{channel + 1} / 力度 {velocity}"
            )

    def _scale_velocity_for_selected_track(self, velocity: int) -> int:
        if self.track_index is None:
            return max(0, min(127, int(velocity)))
        percent = self._track_volume(self.track_index)
        velocity = max(0, min(127, int(velocity)))
        scaled = round(velocity * percent / 100)
        if velocity > 0 and percent > 0:
            scaled = max(1, scaled)
        return max(0, min(127, scaled))

    def _preview_existing_note(self, index: int) -> None:
        if not 0 <= index < len(self.notes):
            return
        note = self.notes[index]
        if note.muted:
            return
        self._preview_note_sound(
            note.note,
            note.channel,
            self._scale_velocity_for_selected_track(note.velocity),
            tick=note.start,
        )

    def _preview_piano_key(self, pitch: int) -> None:
        channel = self._channel_from_label(self.program_channel_var.get())
        if channel is None:
            channel = self._track_channel_numbers()[0]
        try:
            velocity = int(self.velocity_var.get())
        except (tk.TclError, ValueError):
            velocity = 80
        self._preview_note_sound(
            pitch,
            channel,
            self._scale_velocity_for_selected_track(velocity),
            tick=self.playhead_tick,
            show_status=True,
        )

    def _ticks_per_beat(self) -> int:
        if self.editor:
            return max(1, self.editor.midi.ticks_per_beat)
        return 120

    def _time_signature_events(self) -> list[tuple[int, int, int]]:
        if not self.editor:
            return [(0, 4, 4)]

        if self._meta_cache_valid and hasattr(self, "_cached_time_sig_events"):
            return self._cached_time_sig_events

        events = [(0, 4, 4)]
        for track in self.editor.midi.tracks:
            absolute_tick = 0
            for msg in track:
                absolute_tick += msg.time
                if msg.type == "time_signature":
                    events.append(
                        (
                            absolute_tick,
                            max(1, int(msg.numerator)),
                            max(1, int(msg.denominator)),
                        )
                    )

        merged = []
        for tick, numerator, denominator in sorted(events, key=lambda item: item[0]):
            if merged and merged[-1][0] == tick:
                merged[-1] = (tick, numerator, denominator)
            elif merged and merged[-1][1] == numerator and merged[-1][2] == denominator:
                # 跳过相邻的相同拍号事件（冗余事件会导致 _beat_grid_ticks
                # 从非节拍边界位置开始产生偏移的网格线段，形成"双网格线"）
                continue
            else:
                merged.append((tick, numerator, denominator))
        self._cached_time_sig_events = merged
        self._meta_cache_valid = True
        return merged

    def _time_signature_segments(self) -> tuple[list[int], list[tuple[int, int, int, int, int, int]]]:
        if self._time_signature_cache is not None:
            return self._time_signature_cache

        segments: list[tuple[int, int, int, int, int, int]] = []
        start_bar = 0
        for tick, numerator, denominator in self._time_signature_events():
            if segments:
                previous_tick, previous_bar, _, _, _, previous_bar_ticks = segments[-1]
                elapsed = max(0, tick - previous_tick)
                bars = elapsed // previous_bar_ticks
                if elapsed % previous_bar_ticks:
                    bars += 1
                start_bar = previous_bar + bars

            beat_ticks = max(1, round(self._ticks_per_beat() * 4 / denominator))
            bar_ticks = beat_ticks * numerator
            segments.append((tick, start_bar, numerator, denominator, beat_ticks, bar_ticks))

        self._time_signature_cache = ([item[0] for item in segments], segments)
        return self._time_signature_cache

    def _time_signature(self, tick: int | None = None) -> tuple[int, int]:
        tick = self.playhead_tick if tick is None else max(0, int(tick))
        ticks, segments = self._time_signature_segments()
        index = max(0, bisect_right(ticks, tick) - 1)
        _, _, numerator, denominator, _, _ = segments[index]
        return numerator, denominator

    def _format_time_signature_value(self, numerator: int, denominator: int) -> str:
        return f"{max(1, int(numerator))}/{max(1, int(denominator))}"

    def _refresh_time_signature_display(
        self,
        tick: int | None = None,
        force: bool = False,
    ) -> None:
        if not hasattr(self, "time_signature_var"):
            return
        if not force and self._time_signature_entry_has_focus():
            return

        numerator, denominator = self._time_signature(
            self.playhead_tick if tick is None else max(0, int(tick))
        )
        self.time_signature_var.set(self._format_time_signature_value(numerator, denominator))

    def _time_signature_entry_has_focus(self) -> bool:
        try:
            focused_widget_name = self.root.tk.call("focus")
            return bool(focused_widget_name) and str(focused_widget_name) == str(self.time_signature_entry)
        except (AttributeError, tk.TclError):
            return False

    def _parse_time_signature_input(self) -> tuple[int, int] | None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件再修改拍号")
            return None

        value = self.time_signature_var.get().strip().replace("：", ":")
        value = value.replace("／", "/")
        if "/" in value:
            parts = value.split("/", 1)
        elif ":" in value:
            parts = value.split(":", 1)
        else:
            parts = value.split()
        if len(parts) != 2:
            messagebox.showerror("拍号无效", "请输入拍号，例如 4/4、3/4 或 6/8。")
            self._refresh_time_signature_display(force=True)
            return None

        try:
            numerator = int(parts[0].strip())
            denominator = int(parts[1].strip())
        except ValueError:
            messagebox.showerror("拍号无效", "拍号需要是数字，例如 4/4、3/4 或 6/8。")
            self._refresh_time_signature_display(force=True)
            return None

        valid_denominators = {1, 2, 4, 8, 16, 32, 64}
        if not 1 <= numerator <= 64 or denominator not in valid_denominators:
            messagebox.showerror("拍号无效", "分子需要在 1-64，分母需要是 1、2、4、8、16、32 或 64。")
            self._refresh_time_signature_display(force=True)
            return None

        return numerator, denominator

    def _ticks_per_bar_and_beat(self, tick: int | None = None) -> tuple[int, int]:
        numerator, denominator = self._time_signature(tick)
        ticks_per_display_beat = max(1, round(self._ticks_per_beat() * 4 / denominator))
        return ticks_per_display_beat * numerator, ticks_per_display_beat

    def _note_value_ticks(self, label: str, fallback: str) -> int:
        multiplier = NOTE_VALUE_MAP.get(label, NOTE_VALUE_MAP[fallback])
        return max(1, round(self._ticks_per_beat() * multiplier.numerator / multiplier.denominator))

    def _snap_ticks(self) -> int | None:
        multiplier = SNAP_MODE_MAP.get(
            self.quantize_choice_var.get(),
            SNAP_MODE_MAP[DEFAULT_QUANTIZE_LABEL],
        )
        if multiplier is None:
            return None
        return max(1, round(self._ticks_per_beat() * multiplier.numerator / multiplier.denominator))

    def _quantize_ticks(self) -> int:
        return self._snap_ticks() or 1

    def _duration_ticks(self) -> int:
        return self._note_value_ticks(self.duration_choice_var.get(), DEFAULT_DURATION_LABEL)

    def _gm_program_label(self, program: int) -> str:
        program = max(0, min(127, int(program)))
        return GM_PROGRAM_LABELS[program]

    def _parse_program_label(self, value: str) -> int | None:
        value = value.strip()
        if not value:
            return None
        try:
            program = int(value.split(maxsplit=1)[0]) - 1
        except ValueError:
            return None
        if 0 <= program <= 127:
            return program
        return None

    def _channel_label(self, channel: int) -> str:
        label = str(channel + 1)
        if channel == 9:
            label += " 鼓组"
        return label

    def _channel_from_label(self, value: str) -> int | None:
        value = value.strip()
        if value == "全部":
            return None
        try:
            channel = int(value.split(maxsplit=1)[0]) - 1
        except ValueError:
            return None
        if 0 <= channel <= 15:
            return channel
        return None

    def _track_channel_numbers(self, track_index: int | None = None) -> list[int]:
        if not self.editor:
            return [0]

        track_index = self.track_index if track_index is None else track_index
        if track_index is None or not 0 <= track_index < len(self.editor.midi.tracks):
            return [0]

        channels = {
            msg.channel
            for msg in self.editor.midi.tracks[track_index]
            if not getattr(msg, "is_meta", False) and hasattr(msg, "channel")
        }
        return sorted(channels) or [0]

    def _controller_lane_definition(self) -> tuple[str, int | None]:
        label = self.controller_lane_var.get()
        return CONTROLLER_LANE_BY_LABEL.get(
            label,
            CONTROLLER_LANE_BY_LABEL[DEFAULT_CONTROLLER_LANE_LABEL],
        )

    def _controller_lane_label(self) -> str:
        label = self.controller_lane_var.get()
        if label not in CONTROLLER_LANE_BY_LABEL:
            return DEFAULT_CONTROLLER_LANE_LABEL
        return label

    def _controller_lane_control(self) -> int | None:
        _, control = self._controller_lane_definition()
        return control

    def _controller_lane_is_velocity(self) -> bool:
        lane_id, _ = self._controller_lane_definition()
        return lane_id == "velocity"

    def _controller_lane_channels(self) -> list[int]:
        channel = self._channel_from_label(self.program_channel_var.get())
        if channel is not None:
            return [channel]
        return self._track_channel_numbers()

    def _controller_lane_insert_channel(self) -> int:
        return self._controller_lane_channels()[0]

    def _on_program_channel_changed(self) -> None:
        self._refresh_program_display_for_channel()
        if not self._controller_lane_is_velocity():
            self._draw_piano_roll()

    def _on_controller_lane_changed(self) -> None:
        self._invalidate_meta_cache()
        self._draw_piano_roll()
        self._set_status_and_log(f"底部编辑区：{self._controller_lane_label()}")

    def _refresh_program_controls(self) -> None:
        channels = self._track_channel_numbers()
        values = [self._channel_label(channel) for channel in channels]
        if len(channels) > 1:
            values.insert(0, "全部")

        self.program_channel_combo.configure(values=values)
        if self.program_channel_var.get() not in values:
            self.program_channel_var.set(values[0])
        self._refresh_program_display_for_channel()

    def _refresh_program_display_for_channel(self) -> None:
        if (
            not self.editor
            or self.track_index is None
            or not 0 <= self.track_index < len(self.editor.midi.tracks)
        ):
            self.program_var.set(GM_PROGRAM_LABELS[0])
            return

        channel = self._channel_from_label(self.program_channel_var.get())
        if channel is None:
            channel = self._track_channel_numbers()[0]
        self.program_var.set(self._gm_program_label(self._program_at_tick(self.track_index, channel, self.playhead_tick)))

    def _program_at_tick(self, track_index: int, channel: int, tick: int) -> int:
        if not self.editor:
            return 0

        tick = max(0, int(tick))
        program = 0
        absolute_tick = 0
        for msg in self.editor.midi.tracks[track_index]:
            absolute_tick += msg.time
            if absolute_tick > tick:
                break
            if msg.type == "program_change" and msg.channel == channel:
                program = msg.program
        return program

    def _selected_program_channels(self) -> list[int]:
        channel = self._channel_from_label(self.program_channel_var.get())
        if channel is not None:
            return [channel]
        return self._track_channel_numbers()

    def _selected_program(self) -> int | None:
        program = self._parse_program_label(self.program_var.get())
        if program is None:
            messagebox.showerror("音色无效", "请选择一个 General MIDI 音色。")
        return program

    def apply_program_at_current_position(self) -> None:
        if self.track_index is None:
            self._set_status_and_log("请先选择一个轨道再换音色")
            return

        program = self._selected_program()
        if program is None:
            return

        channels = self._selected_program_channels()
        tick = self.playhead_tick
        self._push_undo_snapshot("设置当前位置音色")
        for channel in channels:
            self._set_program_at_tick(self.track_index, tick, channel, program)

        self._after_program_edit()
        self._set_status_and_log(
            f"已在 {self._format_tick_position(tick)} 设置 {len(channels)} 个通道为 {self._gm_program_label(program)}"
        )

    def apply_program_to_current_track(self) -> None:
        if self.track_index is None:
            self._set_status_and_log("请先选择一个轨道再换音色")
            return

        program = self._selected_program()
        if program is None:
            return

        channels = self._selected_program_channels()
        changed = 0
        self._push_undo_snapshot("设置整轨音色")
        for channel in channels:
            changed += self._set_track_program(self.track_index, channel, program)

        self._after_program_edit()
        self._set_status_and_log(
            f"已将整轨 {len(channels)} 个通道设置为 {self._gm_program_label(program)}（处理 {changed} 个音色事件）"
        )

    def _set_program_at_tick(self, track_index: int, tick: int, channel: int, program: int) -> None:
        if not self.editor:
            return

        self.stop_playback(update_status=False)
        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        tick = max(0, int(tick))
        changed = False
        absolute_tick = 0
        for msg in self.editor.midi.tracks[track_index]:
            absolute_tick += msg.time
            if absolute_tick == tick and msg.type == "program_change" and msg.channel == channel:
                msg.program = program
                changed = True

        if not changed:
            self._insert_track_message_event(
                self.editor.midi.tracks[track_index],
                tick,
                Message("program_change", channel=channel, program=program, time=0),
            )

    def _set_track_program(self, track_index: int, channel: int, program: int) -> int:
        if not self.editor:
            return 0

        self.stop_playback(update_status=False)
        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        changed = 0
        for msg in self.editor.midi.tracks[track_index]:
            if msg.type == "program_change" and msg.channel == channel:
                msg.program = program
                changed += 1

        if changed == 0:
            self._insert_track_message_event(
                self.editor.midi.tracks[track_index],
                0,
                Message("program_change", channel=channel, program=program, time=0),
            )
            changed = 1
        return changed

    def _after_program_edit(self) -> None:
        self.dirty = True
        self._invalidate_meta_cache()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._refresh_program_controls()
        self._draw_piano_roll()

    def _tempo_events(self) -> list[tuple[int, int, int, MetaMessage]]:
        if not self.editor:
            return []

        if self._meta_cache_valid and hasattr(self, "_cached_tempo_events"):
            return self._cached_tempo_events

        events = []
        for track_index, track in enumerate(self.editor.midi.tracks):
            absolute_tick = 0
            for order, msg in enumerate(track):
                absolute_tick += msg.time
                if msg.type == "set_tempo":
                    events.append((absolute_tick, track_index, order, msg))
        self._cached_tempo_events = sorted(events, key=lambda item: (item[0], item[1], item[2]))
        self._meta_cache_valid = True
        return self._cached_tempo_events

    def _tempo_at_tick(self, tick: int) -> int:
        tick = max(0, int(tick))
        tempo = 500000
        for event_tick, _, _, msg in self._tempo_events():
            if event_tick > tick:
                break
            tempo = int(msg.tempo)
        return tempo

    def _current_tempo(self) -> int:
        return self._tempo_at_tick(self.playhead_tick)

    def _current_bpm(self) -> float:
        return float(tempo2bpm(self._current_tempo()))

    def _format_bpm_value(self, bpm: float) -> str:
        if abs(round(bpm) - bpm) < 0.005:
            return str(int(round(bpm)))
        return f"{bpm:.2f}".rstrip("0").rstrip(".")

    def _refresh_bpm_display(self, tick: int | None = None, force: bool = False) -> None:
        if not force and self._bpm_entry_has_focus():
            return

        tempo = self._tempo_at_tick(self.playhead_tick if tick is None else max(0, int(tick)))
        self.bpm_var.set(self._format_bpm_value(float(tempo2bpm(tempo))))

    def _bpm_entry_has_focus(self) -> bool:
        try:
            focused_widget_name = self.root.tk.call("focus")
            return bool(focused_widget_name) and str(focused_widget_name) == str(self.bpm_entry)
        except (AttributeError, tk.TclError):
            return False

    def _parse_bpm_input(self) -> float | None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件再修改 BPM")
            return None

        try:
            bpm = float(self.bpm_var.get().strip())
        except ValueError:
            messagebox.showerror("BPM 无效", "请输入数字 BPM，例如 120 或 92.5。")
            self._refresh_bpm_display(force=True)
            return None

        if not 1 <= bpm <= 999:
            messagebox.showerror("BPM 无效", "BPM 需要在 1 到 999 之间。")
            self._refresh_bpm_display(force=True)
            return None

        return bpm

    def apply_bpm_change(self) -> None:
        bpm = self._parse_bpm_input()
        if bpm is None:
            return

        self._push_undo_snapshot("设置当前位置 BPM")
        self._set_bpm_at_tick(self.playhead_tick, bpm)

    def apply_global_bpm_change(self) -> None:
        bpm = self._parse_bpm_input()
        if bpm is None:
            return

        tempo_event_count = len(self._tempo_events())
        if tempo_event_count > 1 and not messagebox.askyesno(
            "统一 BPM",
            f"这个文件有 {tempo_event_count} 个速度事件。统一 BPM 会抹平原来的变速效果，要继续吗？",
        ):
            self._refresh_bpm_display(force=True)
            return

        self._push_undo_snapshot("统一 BPM")
        self._set_global_bpm(bpm)

    def apply_time_signature_change(self) -> None:
        parsed = self._parse_time_signature_input()
        if parsed is None:
            return

        numerator, denominator = parsed
        self._push_undo_snapshot("设置当前位置拍号")
        self._set_time_signature_at_tick(self.playhead_tick, numerator, denominator)

    def _set_bpm_at_tick(self, tick: int, bpm: float) -> None:
        if not self.editor:
            return

        self.stop_playback(update_status=False)
        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        tick = max(0, int(tick))
        tempo = int(bpm2tempo(bpm))
        changed = 0
        for event_tick, _, _, msg in self._tempo_events():
            if event_tick == tick:
                msg.tempo = tempo
                changed += 1

        if changed == 0:
            if not self.editor.midi.tracks:
                self.editor.midi.tracks.append(MidiTrack())
            self._insert_tempo_event(self.editor.midi.tracks[0], tick, tempo)
            changed = 1

        self.dirty = True
        self._after_tempo_edit()
        self._set_status_and_log(
            f"已在 {self._format_tick_position(tick)} 设置 {self._format_bpm_value(bpm)} BPM"
        )

    def _set_global_bpm(self, bpm: float) -> None:
        if not self.editor:
            return

        self.stop_playback(update_status=False)
        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        tempo = int(bpm2tempo(bpm))
        changed = 0
        for _, _, _, msg in self._tempo_events():
            msg.tempo = tempo
            changed += 1

        if changed == 0:
            if not self.editor.midi.tracks:
                self.editor.midi.tracks.append(MidiTrack())
            self._insert_tempo_event(self.editor.midi.tracks[0], 0, tempo)
            changed = 1

        self.dirty = True
        self._after_tempo_edit()
        self._set_status_and_log(
            f"已将 {changed} 个速度事件统一为 {self._format_bpm_value(bpm)} BPM"
        )

    def _set_time_signature_at_tick(self, tick: int, numerator: int, denominator: int) -> None:
        if not self.editor:
            return

        self.stop_playback(update_status=False)
        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        tick = max(0, int(tick))
        numerator = max(1, min(64, int(numerator)))
        denominator = max(1, min(64, int(denominator)))
        changed = 0
        for track in self.editor.midi.tracks:
            absolute_tick = 0
            for msg in track:
                absolute_tick += msg.time
                if (
                    absolute_tick == tick
                    and msg.type == "time_signature"
                ):
                    msg.numerator = numerator
                    msg.denominator = denominator
                    changed += 1

        if changed == 0:
            if not self.editor.midi.tracks:
                self.editor.midi.tracks.append(MidiTrack())
            self._insert_track_message_event(
                self.editor.midi.tracks[0],
                tick,
                MetaMessage(
                    "time_signature",
                    numerator=numerator,
                    denominator=denominator,
                    time=0,
                ),
            )
            changed = 1

        self.dirty = True
        self._after_time_signature_edit()
        self._set_status_and_log(
            f"已在 {self._format_tick_position(tick)} 设置拍号 "
            f"{self._format_time_signature_value(numerator, denominator)}"
        )

    def _insert_tempo_event(self, track: MidiTrack, tick: int, tempo: int) -> None:
        absolute_tick = 0
        events = []
        end_of_track_tick = 0

        for order, msg in enumerate(track):
            absolute_tick += msg.time
            if msg.type == "end_of_track":
                end_of_track_tick = max(end_of_track_tick, absolute_tick)
                continue
            events.append((absolute_tick, 1, order, msg.copy(time=0)))

        events.append((tick, 0, -1, MetaMessage("set_tempo", tempo=tempo, time=0)))
        final_tick = max([event[0] for event in events] + [end_of_track_tick], default=tick)
        events.append(
            (
                final_tick,
                3,
                len(events),
                MetaMessage("end_of_track", time=0),
            )
        )
        events.sort(key=lambda item: (item[0], item[1], item[2]))

        track.clear()
        last_tick = 0
        for event_tick, _, _, msg in events:
            track.append(msg.copy(time=max(0, event_tick - last_tick)))
            last_tick = event_tick

    def _insert_track_message_event(self, track: MidiTrack, tick: int, message) -> None:
        tick = max(0, int(tick))
        absolute_tick = 0
        events = []
        end_of_track_tick = 0

        for order, msg in enumerate(track):
            absolute_tick += msg.time
            if msg.type == "end_of_track":
                end_of_track_tick = max(end_of_track_tick, absolute_tick)
                continue
            events.append((absolute_tick, 1, order, msg.copy(time=0)))

        events.append((tick, 0, -1, message.copy(time=0)))
        final_tick = max([event[0] for event in events] + [end_of_track_tick], default=tick)
        events.append(
            (
                final_tick,
                3,
                len(events),
                MetaMessage("end_of_track", time=0),
            )
        )
        events.sort(key=lambda item: (item[0], item[1], item[2]))

        track.clear()
        last_tick = 0
        for event_tick, _, _, msg in events:
            track.append(msg.copy(time=max(0, event_tick - last_tick)))
            last_tick = event_tick

    def _set_controller_at_tick(
        self,
        track_index: int,
        tick: int,
        channel: int,
        control: int,
        value: int,
    ) -> tuple[Message | None, bool, bool]:
        if not self.editor:
            return None, False, False

        tick = max(0, int(tick))
        channel = max(0, min(15, int(channel)))
        control = max(0, min(127, int(control)))
        value = max(0, min(127, int(value)))

        absolute_tick = 0
        target: Message | None = None
        changed = False
        for msg in self.editor.midi.tracks[track_index]:
            absolute_tick += msg.time
            if (
                absolute_tick == tick
                and msg.type == "control_change"
                and msg.channel == channel
                and msg.control == control
            ):
                target = msg
                if msg.value != value:
                    msg.value = value
                    changed = True

        if target is not None:
            return target, changed, False

        self._insert_track_message_event(
            self.editor.midi.tracks[track_index],
            tick,
            Message(
                "control_change",
                channel=channel,
                control=control,
                value=value,
                time=0,
            ),
        )

        absolute_tick = 0
        for msg in self.editor.midi.tracks[track_index]:
            absolute_tick += msg.time
            if (
                absolute_tick == tick
                and msg.type == "control_change"
                and msg.channel == channel
                and msg.control == control
                and msg.value == value
            ):
                return msg, True, True
        return None, True, True

    def _after_tempo_edit(self) -> None:
        self._invalidate_meta_cache()
        self._invalidate_timing_cache()
        self._refresh_bpm_display(force=True)
        self._sync_playback_position_display(self.playhead_tick)
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)

    def _after_time_signature_edit(self) -> None:
        self._invalidate_meta_cache()
        self._invalidate_timing_cache()
        self._sync_playback_position_display(self.playhead_tick)
        self._refresh_time_signature_display(force=True)
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._refresh_note_property_panel()
        self._draw_piano_roll()

    def _format_tick_position(self, tick: int, include_subtick: bool = True) -> str:
        tick = max(0, int(tick))
        ticks, segments = self._time_signature_segments()
        index = max(0, bisect_right(ticks, tick) - 1)
        start_tick, start_bar, _, _, ticks_per_beat, ticks_per_bar = segments[index]
        bar_remainder = tick - start_tick
        bar = start_bar + bar_remainder // ticks_per_bar + 1
        bar_remainder %= ticks_per_bar
        beat = bar_remainder // ticks_per_beat + 1
        beat_tick = bar_remainder % ticks_per_beat
        if include_subtick:
            return f"{bar}.{beat}.{beat_tick:03d}"
        return f"{bar}.{beat}"

    def _parse_tick_position(self, value: str) -> int | None:
        value = value.strip()
        if not value:
            return None
        if value.isdigit():
            return int(value)

        parts = value.replace(":", ".").split(".")
        if len(parts) not in (2, 3):
            return None
        try:
            bar = max(1, int(parts[0]))
            beat = max(1, int(parts[1]))
            beat_tick = max(0, int(parts[2])) if len(parts) == 3 else 0
        except ValueError:
            return None

        bar_index = bar - 1
        _, segments = self._time_signature_segments()
        segment = segments[-1]
        for index, item in enumerate(segments):
            next_start_bar = segments[index + 1][1] if index + 1 < len(segments) else None
            if next_start_bar is None or bar_index < next_start_bar:
                segment = item
                break

        start_tick, start_bar, _, _, ticks_per_beat, ticks_per_bar = segment
        return (
            start_tick
            + max(0, bar_index - start_bar) * ticks_per_bar
            + (beat - 1) * ticks_per_beat
            + beat_tick
        )

    def _tick_to_seconds(self, tick: int) -> float:
        if not self.editor:
            return 0.0

        tick = max(0, int(tick))
        ticks, segments = self._tempo_segments()
        index = max(0, bisect_right(ticks, tick) - 1)
        start_tick, tempo, start_seconds = segments[index]
        return start_seconds + tick2second(tick - start_tick, self._ticks_per_beat(), tempo)

    def _tempo_segments(self) -> tuple[list[int], list[tuple[int, int, float]]]:
        if self._tempo_cache is not None:
            return self._tempo_cache

        if not self.editor:
            self._tempo_cache = ([0], [(0, 500000, 0.0)])
            return self._tempo_cache

        ticks_per_beat = self._ticks_per_beat()
        tempo = 500000
        last_tick = 0
        seconds = 0.0
        segments: list[tuple[int, int, float]] = [(0, tempo, seconds)]

        for event_tick, _, _, msg in self._tempo_events():
            if event_tick > last_tick:
                seconds += tick2second(event_tick - last_tick, ticks_per_beat, tempo)
                last_tick = event_tick
            tempo = msg.tempo

            if segments[-1][0] == event_tick:
                segments[-1] = (event_tick, tempo, seconds)
            else:
                segments.append((event_tick, tempo, seconds))

        self._tempo_cache = ([item[0] for item in segments], segments)
        return self._tempo_cache

    def _beat_grid_ticks(self, start_tick: int, end_tick: int) -> list[int]:
        start_tick = max(0, int(start_tick))
        end_tick = max(start_tick, int(end_tick))
        _, segments = self._time_signature_segments()
        beat_ticks = []

        for index, (segment_start, _, _, _, beat_length, _) in enumerate(segments):
            segment_end = segments[index + 1][0] if index + 1 < len(segments) else end_tick
            segment_end = min(segment_end, end_tick)
            if segment_end < start_tick or segment_start > end_tick:
                continue

            first_tick = max(start_tick, segment_start)
            beat_index = max(0, (first_tick - segment_start + beat_length - 1) // beat_length)
            tick = segment_start + beat_index * beat_length
            while tick <= segment_end:
                beat_ticks.append(tick)
                tick += beat_length

        return sorted(set(beat_ticks))

    def _invalidate_timing_cache(self) -> None:
        self._tempo_cache = None
        self._time_signature_cache = None

    def _invalidate_meta_cache(self) -> None:
        self._meta_cache_valid = False
        for name in (
            "_cached_time_sig_events",
            "_cached_tempo_events",
            "_cached_program_events",
            "_cached_program_events_key",
            "_cached_controller_events",
            "_cached_controller_events_key",
        ):
            if hasattr(self, name):
                delattr(self, name)

    def _invalidate_note_view_index(self) -> None:
        self._note_view_index = None

    def _invalidate_reference_note_cache(self, track_index: int | None = None) -> None:
        if track_index is None:
            self.reference_notes_cache.clear()
            self._reference_note_view_indexes.clear()
            return

        self.reference_notes_cache.pop(track_index, None)
        self._reference_note_view_indexes.pop(track_index, None)

    def _format_seconds(self, seconds: float) -> str:
        milliseconds = max(0, round(seconds * 1000))
        minutes, ms = divmod(milliseconds, 60000)
        secs, ms = divmod(ms, 1000)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}.{ms:03d}"
        return f"{minutes:02d}:{secs:02d}.{ms:03d}"

    def _format_tick_time(self, tick: int) -> str:
        return self._format_seconds(self._tick_to_seconds(tick))

    def _sync_playback_position_display(self, tick: int) -> None:
        self.playback_start_var.set(max(0, int(tick)))
        self.playback_position_var.set(self._format_tick_position(tick))
        self.playback_time_var.set(self._format_tick_time(tick))
        self._refresh_bpm_display(tick=tick)
        self._refresh_time_signature_display(tick=tick)
        if hasattr(self, "program_var"):
            self._refresh_program_display_for_channel()

    def _get_playback_start_tick(self) -> int:
        tick = self._parse_tick_position(self.playback_position_var.get())
        if tick is None:
            tick = max(0, int(self.playback_start_var.get() or 0))
        self._sync_playback_position_display(tick)
        return tick

    def _reset_loop_range(self) -> None:
        start = 0
        ticks_per_bar, _ = self._ticks_per_bar_and_beat(0)
        end = max(1, ticks_per_bar)
        self.loop_start_var.set(self._format_tick_position(start))
        self.loop_end_var.set(self._format_tick_position(end))

    def _parse_loop_tick(self, value: str) -> int | None:
        tick = self._parse_tick_position(value)
        return None if tick is None else max(0, int(tick))

    def _normalize_loop_entries(self, show_error: bool = True) -> bool:
        start = self._parse_loop_tick(self.loop_start_var.get())
        end = self._parse_loop_tick(self.loop_end_var.get())
        if start is None or end is None:
            if show_error:
                messagebox.showerror("循环范围无效", "请输入循环起点和终点，例如 5.1.000。")
            return False
        if end <= start:
            if show_error:
                messagebox.showerror("循环范围无效", "循环终点需要晚于循环起点。")
            return False

        self.loop_start_var.set(self._format_tick_position(start))
        self.loop_end_var.set(self._format_tick_position(end))
        self._draw_piano_roll()
        return True

    def _get_loop_bounds(self) -> tuple[int, int] | None:
        if not self.loop_enabled_var.get():
            return None
        if not self._normalize_loop_entries():
            return None

        start = self._parse_loop_tick(self.loop_start_var.get())
        end = self._parse_loop_tick(self.loop_end_var.get())
        if start is None or end is None or end <= start:
            return None
        return start, end

    def _loop_bounds_for_display(self) -> tuple[int, int] | None:
        if not hasattr(self, "loop_start_var") or not hasattr(self, "loop_end_var"):
            return None
        start = self._parse_loop_tick(self.loop_start_var.get())
        end = self._parse_loop_tick(self.loop_end_var.get())
        if start is None or end is None or end <= start:
            return None
        return start, end

    def set_loop_start_from_playhead(self) -> None:
        start = max(0, int(self.playhead_tick))
        end = self._parse_loop_tick(self.loop_end_var.get())
        if end is None or end <= start:
            ticks_per_bar, _ = self._ticks_per_bar_and_beat(start)
            end = start + max(1, ticks_per_bar)
        self.loop_start_var.set(self._format_tick_position(start))
        self.loop_end_var.set(self._format_tick_position(end))
        self._draw_piano_roll()
        self._set_status_and_log(f"循环起点：{self.loop_start_var.get()}")

    def set_loop_end_from_playhead(self) -> None:
        end = max(0, int(self.playhead_tick))
        start = self._parse_loop_tick(self.loop_start_var.get())
        if start is None:
            start = 0
        if end <= start:
            ticks_per_bar, _ = self._ticks_per_bar_and_beat(end)
            start = max(0, end - max(1, ticks_per_bar))
            if end <= start:
                end = start + max(1, ticks_per_bar)
        self.loop_start_var.set(self._format_tick_position(start))
        self.loop_end_var.set(self._format_tick_position(end))
        self._draw_piano_roll()
        self._set_status_and_log(f"循环终点：{self.loop_end_var.get()}")

    def _get_playback_volume_percent(self) -> int:
        try:
            current = int(self.playback_volume_var.get())
        except (tk.TclError, ValueError):
            current = None
        percent = max(25, min(500, current or 150))
        if current != percent:
            self.playback_volume_var.set(percent)
        return percent

    def _get_metronome_velocity(self) -> int:
        try:
            current = int(self.metronome_velocity_var.get())
        except (tk.TclError, ValueError):
            current = None
        velocity = max(1, min(127, current or 90))
        if current != velocity:
            self.metronome_velocity_var.set(velocity)
        return velocity

    def set_playback_start(self, tick: int, redraw: bool = True) -> None:
        tick = max(0, int(tick))
        self.playhead_tick = tick
        self._sync_playback_position_display(tick)
        if redraw:
            self._draw_piano_roll()
        else:
            self._move_playhead(tick)
        self._set_status_and_log(
            f"播放起点：{self._format_tick_position(tick)} / {self._format_tick_time(tick)}"
        )

    def reset_playback_start(self) -> None:
        self.set_playback_start(0)

    def _on_playback_start_entry(self) -> None:
        self.set_playback_start(self._get_playback_start_tick())

    def play_all(self) -> None:
        self._start_playback(track_index=None)

    def toggle_play_all(self) -> None:
        self._toggle_playback(track_index=None)

    def play_current_track(self) -> None:
        if self.track_index is None:
            self._set_status_and_log("请先选择一个轨道再播放当前轨")
            return
        self._start_playback(track_index=self.track_index)

    def toggle_current_track(self) -> None:
        if self.track_index is None:
            self._set_status_and_log("请先选择一个轨道再播放当前轨")
            return
        self._toggle_playback(track_index=self.track_index)

    def _toggle_playback(self, track_index: int | None) -> None:
        if self.playback:
            if self.playback.is_running():
                if self._stop_requested:
                    self._pending_resume_track_index = track_index
                    self._set_status_and_log("正在暂停播放，停止完成后继续")
                else:
                    self._request_playback_stop("pause", "正在暂停播放")
                return

            self._pending_resume_track_index = track_index
            self._set_status_and_log("正在整理播放状态，稍后继续")
            return

        self._start_playback(track_index=track_index)

    def _start_playback(self, track_index: int | None) -> None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件再播放")
            return

        if self.playback:
            if self.playback.is_running():
                self._request_playback_stop("stop", "正在停止播放")
            else:
                self._pending_resume_track_index = track_index
                self._set_status_and_log("正在整理播放状态，稍后开始")
            return

        if self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        output_name = self._selected_output_name()
        playable_tracks = self._effective_playback_track_indexes(track_index)
        if not playable_tracks:
            self._set_status_and_log("没有可播放轨道：检查静音/独奏或是否勾选包含设置轨")
            return

        target = "全部轨道" if track_index is None else f"轨道 {track_index}"
        start_tick = self._get_playback_start_tick()
        loop_bounds = self._get_loop_bounds()
        if self.loop_enabled_var.get() and loop_bounds is None:
            return
        if loop_bounds is not None and not loop_bounds[0] <= start_tick < loop_bounds[1]:
            start_tick = loop_bounds[0]
            self._sync_playback_position_display(start_tick)
        volume_percent = self._get_playback_volume_percent()
        metronome_velocity = self._get_metronome_velocity()
        self._close_note_previewer()

        self._mute_notes_for_playback(playable_tracks)

        def done(error: Exception | None, stopped: bool) -> None:
            try:
                self.root.after(0, self._on_playback_finished, error, stopped)
            except tk.TclError:
                pass

        self._stop_requested = False
        self._playback_stop_reason = "stop"
        self._pending_resume_track_index = NO_PENDING_RESUME
        self.playback = MidiPlayback(
            self.editor.midi,
            output_name=output_name,
            track_index=track_index,
            done_callback=done,
            progress_callback=self._schedule_playback_progress,
            options=PlaybackOptions(
                lift_mute_controllers=self.lift_mute_controllers_var.get(),
                include_silent_control_tracks=self.include_silent_control_tracks_var.get(),
                start_tick=start_tick,
                volume_percent=volume_percent,
                scale_note_velocity=not self.preserve_velocity_var.get(),
                metronome_enabled=self.metronome_enabled_var.get(),
                metronome_velocity=metronome_velocity,
                loop_enabled=loop_bounds is not None,
                loop_start_tick=loop_bounds[0] if loop_bounds else 0,
                loop_end_tick=loop_bounds[1] if loop_bounds else 0,
                muted_track_indexes=self._muted_track_indexes() if track_index is None else (),
                solo_track_indexes=self._solo_track_indexes() if track_index is None else (),
                track_volume_percent=self._track_volume_pairs(),
                track_pan_values=self._track_pan_pairs(),
            ),
        )
        self._set_playback_controls(is_playing=True)
        self._move_playhead(start_tick)
        loop_text = ""
        if loop_bounds is not None:
            loop_text = (
                f"（循环 {self._format_tick_position(loop_bounds[0])}"
                f" - {self._format_tick_position(loop_bounds[1])}）"
            )
        self._set_status_and_log(
            f"正在从 {self._format_tick_position(start_tick)} / {self._format_tick_time(start_tick)} 播放：{target}{loop_text}"
        )
        self.playback.start()

    def _request_playback_stop(self, reason: str, status: str | None = None) -> None:
        if not self.playback or not self.playback.is_running():
            return

        self._stop_requested = True
        self._playback_stop_reason = reason
        self.playback.stop()
        if status:
            self._set_status_and_log(status)

    def stop_playback(self, update_status: bool = True) -> None:
        self._pending_resume_track_index = NO_PENDING_RESUME
        if self.playback and self.playback.is_running():
            status = "正在停止播放" if update_status else None
            self._request_playback_stop("stop", status)
            return

        self.playback = None
        self._stop_requested = False
        self._playback_stop_reason = "stop"
        self._set_playback_controls(is_playing=False)
        self._restore_muted_notes()
        if update_status:
            self._set_status_and_log("播放已停止")

    def _on_playback_finished(self, error: Exception | None, stopped: bool) -> None:
        pending_resume_track_index = self._pending_resume_track_index
        stop_reason = self._playback_stop_reason

        self.playback = None
        self._stop_requested = False
        self._playback_stop_reason = "stop"
        self._pending_resume_track_index = NO_PENDING_RESUME
        self._set_playback_controls(is_playing=False)
        self._restore_muted_notes()

        if error:
            messagebox.showerror("播放失败", str(error))
            self._set_status_and_log("播放失败")
        elif pending_resume_track_index is not NO_PENDING_RESUME:
            self._start_playback(track_index=pending_resume_track_index)
        elif stopped:
            if stop_reason == "pause":
                self._set_status_and_log("播放已暂停：按空格继续")
            else:
                self._set_status_and_log("播放已停止")
        else:
            self._set_status_and_log("播放完成")

    def _mute_notes_for_playback(self, track_indexes: list[int] | tuple[int, ...]) -> None:
        """Temporarily zero note_on velocity for muted notes during playback."""
        self._muted_note_restore = []
        if not self.editor:
            return

        muted_signatures = getattr(self.editor, "_muted_signatures", {})
        if not muted_signatures:
            return

        for track_index in track_indexes:
            if not 0 <= track_index < len(self.editor.midi.tracks):
                continue
            muted_set = muted_signatures.get(track_index, set())
            if not muted_set:
                continue

            absolute_tick = 0
            track = self.editor.midi.tracks[track_index]
            for msg in track:
                absolute_tick += msg.time
                if (
                    msg.type == "note_on"
                    and getattr(msg, "velocity", 0) > 0
                    and (msg.note, getattr(msg, "channel", 0), absolute_tick) in muted_set
                ):
                    self._muted_note_restore.append(
                        (
                            track_index,
                            absolute_tick,
                            msg.note,
                            getattr(msg, "channel", 0),
                            msg.velocity,
                        )
                    )
                    msg.velocity = 0

    def _restore_muted_notes(self) -> None:
        """恢复播放期间被置零的静音音符的原始力度。"""
        restore = self._muted_note_restore
        self._muted_note_restore = []
        if not restore or not self.editor:
            return

        restore_map: dict[tuple[int, int, int, int], list[int]] = {}
        for track_index, tick, note, channel, velocity in restore:
            restore_map.setdefault((track_index, tick, note, channel), []).append(velocity)

        for track_index in sorted({item[0] for item in restore}):
            if not 0 <= track_index < len(self.editor.midi.tracks):
                continue
            absolute_tick = 0
            for msg in self.editor.midi.tracks[track_index]:
                absolute_tick += msg.time
                if msg.type != "note_on" or getattr(msg, "velocity", 0) != 0:
                    continue
                key = (
                    track_index,
                    absolute_tick,
                    msg.note,
                    getattr(msg, "channel", 0),
                )
                velocities = restore_map.get(key)
                if velocities:
                    msg.velocity = velocities.pop(0)
                    if not velocities:
                        restore_map.pop(key, None)

    def _set_playback_controls(self, is_playing: bool) -> None:
        play_state = tk.DISABLED if is_playing else tk.NORMAL
        stop_state = tk.NORMAL if is_playing else tk.DISABLED
        self.play_all_button.configure(state=play_state)
        self.play_track_button.configure(state=play_state)
        self.stop_button.configure(state=stop_state)

    def _schedule_playback_progress(self, tick: int) -> None:
        try:
            self.root.after(0, self._update_playback_progress, tick)
        except tk.TclError:
            pass

    def _update_playback_progress(self, tick: int) -> None:
        tick = max(0, int(tick))
        self._sync_playback_position_display(tick)
        self._move_playhead(tick)
        if self._scroll_playhead_into_view(tick):
            self._redraw_visible_layers()

    def _on_x_scrollbar(self, *args) -> None:
        self.canvas.xview(*args)
        self._redraw_visible_layers()

    def _on_y_scrollbar(self, *args) -> None:
        self.canvas.yview(*args)
        self._redraw_visible_layers()

    def _move_playhead(self, tick: int) -> None:
        self.playhead_tick = max(0, int(tick))
        items = self.canvas.find_withtag("playhead")
        if not items:
            return

        x = self._tick_to_x(self.playhead_tick)
        try:
            _, y1, _, y2 = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            y1, y2 = 0, self._canvas_content_height()

        self.canvas.coords("playhead", x, y1, x, y2)
        for item in self.canvas.find_withtag("sticky-playhead"):
            coords = self.canvas.coords(item)
            if len(coords) >= 4:
                self.canvas.coords(item, x, coords[1], x, coords[3])
        self._raise_canvas_layers()
        self._redraw_overview_viewport()

    def _scroll_playhead_into_view(self, tick: int) -> bool:
        items = self.canvas.find_withtag("playhead")
        if not items:
            return False

        x = self._tick_to_x(tick)
        left = self.canvas.canvasx(0)
        right = self.canvas.canvasx(max(1, self.canvas.winfo_width()))
        margin = 80
        if left + margin <= x <= right - margin:
            return False

        try:
            x1, _, x2, _ = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            return False

        view_width = max(1, right - left)
        total_width = max(view_width, x2 - x1)
        target_left = max(x1, min(x2 - view_width, x - view_width * 0.2))
        self.canvas.xview_moveto((target_left - x1) / total_width)
        return True

    def show_playback_report(self) -> None:
        if not self.editor:
            self._set_status_and_log("请先打开 MIDI 文件再查看播放报告")
            return

        summaries = summarize_tracks(self.editor.midi)
        port_tracks = [item for item in summaries if item["midi_ports"]]
        silent_tracks = [item for item in summaries if item["note_on"] == 0]
        silent_channel_tracks = [
            item for item in silent_tracks if item["channels"]
        ]

        lines = [
            "播放报告",
            "",
            f"MIDI 类型：{self.editor.midi.type}",
            f"每拍 Tick：{self.editor.midi.ticks_per_beat}",
            f"当前位置 BPM：{self._format_bpm_value(self._current_bpm())}",
            f"轨道数：{len(self.editor.midi.tracks)}",
            "",
        ]
        tempo_event_count = len(self._tempo_events())
        if tempo_event_count > 1:
            lines.append(
                f"这个文件有 {tempo_event_count} 个速度事件；工具栏 BPM 显示当前位置速度，点“当前”只改当前位置，点“统一”才会抹平变速。"
            )
            lines.append("")
        if port_tracks:
            lines.append(
                "这个文件使用了 MIDI port 元事件。当前播放器会把所有消息发送到一个输出端口，所以依赖多个端口的文件可能不会完全像 DAW 里一样发声。"
            )
            lines.append("")
        if silent_tracks:
            lines.append(
                f"{len(silent_tracks)} 条轨道没有 note_on 事件；它们通常是速度、标记、歌词或控制器轨。"
            )
            lines.append("")
        if silent_channel_tracks:
            lines.append(
                "带有通道消息但没有音符的轨道，播放全部时默认会跳过；勾选“包含设置轨”后才会播放。这样可以避免纯控制轨静音或改变有声轨道。"
            )
            lines.append("")

        muted_by_expression = [
            item
            for item in summaries
            if item["zero_volume_ticks"] or item["zero_expression_ticks"]
        ]
        if muted_by_expression:
            lines.append(
                "有些轨道会发送音量或表情值 0。排查播放问题时，可勾选“抬高静音 CC”来听到这些轨道。"
            )
            lines.append("")

        for item in summaries:
            channels = ", ".join(str(value) for value in item["channels"]) or "-"
            programs = ", ".join(str(value) for value in item["programs"]) or "-"
            ports = ", ".join(str(value) for value in item["midi_ports"]) or "-"
            warnings = []
            if item["zero_volume_ticks"]:
                warnings.append("音量变为 0")
            if item["zero_expression_ticks"]:
                warnings.append("表情变为 0")
            warning_text = f" ({'; '.join(warnings)})" if warnings else ""
            lines.append(
                f"{item['index']}: {item['name']} | 音符={item['note_on']} | 通道={channels} | 音色={programs} | 端口={ports}{warning_text}"
            )

        self._show_text_window("播放报告", "\n".join(lines))

    def _show_text_window(self, title: str, text: str) -> None:
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry("780x520")
        text_box = tk.Text(window, wrap=tk.WORD)
        scroll = ttk.Scrollbar(window, orient=tk.VERTICAL, command=text_box.yview)
        text_box.configure(yscrollcommand=scroll.set)
        text_box.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        window.rowconfigure(0, weight=1)
        window.columnconfigure(0, weight=1)
        text_box.insert("1.0", text)
        text_box.configure(state=tk.DISABLED)

    def _set_status_and_log(self, text: str) -> None:
        """设置状态栏文本并追加到操作日志"""
        self.status_var.set(text)
        if hasattr(self, "operation_log") and self.operation_log.winfo_exists():
            self.operation_log.configure(state=tk.NORMAL)
            self.operation_log.insert(tk.END, text + "\n")
            self.operation_log.see(tk.END)
            self.operation_log.configure(state=tk.DISABLED)

    def open_dialog(self) -> None:
        if not self._confirm_discard_or_save():
            return
        file_path = filedialog.askopenfilename(
            title="打开 MIDI 文件",
            filetypes=(("MIDI 文件", "*.mid *.midi"), ("所有文件", "*.*")),
        )
        if file_path:
            self.open_file(file_path)

    def open_file(self, file_path: str) -> None:
        self.stop_playback(update_status=False)
        try:
            self.editor = MidiEditor(file_path)
        except Exception as exc:
            messagebox.showerror("打开失败", str(exc))
            return

        self.file_path = file_path
        self.file_var.set(file_path)
        self.dirty = False
        self.track_dirty = False
        self.undo_stack.clear()
        self._invalidate_meta_cache()
        self._invalidate_timing_cache()
        self._refresh_bpm_display()
        self._refresh_time_signature_display()
        self.playhead_tick = 0
        self.track_index = None
        self._invalidate_note_view_index()
        self._invalidate_reference_note_cache()
        self._reset_track_mixer_states()
        self._sync_playback_position_display(0)
        self._reset_loop_range()
        self._set_note_selection(set())
        self._refresh_tracks()
        first = self.track_tree.get_children()
        if first:
            self.track_tree.selection_set(first[0])
            self.track_tree.focus(first[0])
            self._load_track(0)
        else:
            self.track_index = None
            self.notes = []
            self._draw_empty_canvas()
        self._set_status_and_log(f"已加载：{file_path}")

    def save(self) -> bool:
        if not self.editor:
            return False
        if not self.file_path:
            return self.save_as()

        try:
            if self.track_dirty:
                self._commit_notes_to_editor(mark_dirty=False)
            self.editor.save(self.file_path)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return False

        self.dirty = False
        self.undo_stack.clear()
        self._set_status_and_log(f"已保存：{self.file_path}")
        self._refresh_tracks(keep_selection=True)
        return True

    def save_as(self) -> bool:
        if not self.editor:
            return False
        file_path = filedialog.asksaveasfilename(
            title="保存 MIDI 文件",
            defaultextension=".mid",
            filetypes=(("MIDI 文件", "*.mid *.midi"), ("所有文件", "*.*")),
        )
        if not file_path:
            return False

        self.file_path = file_path
        self.file_var.set(file_path)
        return self.save()

    def close(self) -> None:
        if self._confirm_discard_or_save():
            self.stop_playback(update_status=False)
            self._close_note_previewer()
            self.root.destroy()

    def _confirm_discard_or_save(self) -> bool:
        if not self.dirty:
            return True

        answer = messagebox.askyesnocancel(
            "未保存的更改",
            "继续前要保存更改吗？",
        )
        if answer is None:
            return False
        if answer:
            return self.save()
        return True

    def _reset_track_mixer_states(self) -> None:
        self.track_mute_states.clear()
        self.track_solo_states.clear()
        self.track_volume_percent.clear()
        self.track_pan_values.clear()
        self.track_colors.clear()
        self._refresh_track_mixer_controls()

    def _track_is_muted(self, track_index: int) -> bool:
        return bool(self.track_mute_states.get(track_index, False))

    def _track_is_soloed(self, track_index: int) -> bool:
        return bool(self.track_solo_states.get(track_index, False))

    def _track_volume(self, track_index: int) -> int:
        return max(0, min(200, int(self.track_volume_percent.get(track_index, 100))))

    def _track_pan(self, track_index: int) -> int:
        return max(-64, min(63, int(self.track_pan_values.get(track_index, 0))))

    def _track_pan_cc(self, track_index: int) -> int:
        return max(0, min(127, self._track_pan(track_index) + 64))

    def _track_pan_label(self, track_index: int) -> str:
        pan = self._track_pan(track_index)
        if pan < 0:
            return f"L{abs(pan)}"
        if pan > 0:
            return f"R{pan}"
        return "C"

    def _track_color(self, track_index: int) -> str:
        return self.track_colors.get(
            track_index,
            TRACK_COLOR_PALETTE[track_index % len(TRACK_COLOR_PALETTE)],
        )

    def _track_color_outline(self, track_index: int) -> str:
        color = self._track_color(track_index).lstrip("#")
        if len(color) != 6:
            return "#1f2937"
        red = max(0, int(color[0:2], 16) - 40)
        green = max(0, int(color[2:4], 16) - 40)
        blue = max(0, int(color[4:6], 16) - 40)
        return f"#{red:02x}{green:02x}{blue:02x}"

    def _track_color_tag(self, track_index: int) -> str:
        tag = f"track-color-{track_index}"
        if hasattr(self, "track_tree"):
            self.track_tree.tag_configure(tag, foreground=self._track_color(track_index))
        return tag

    def _track_tree_tags(self, track_index: int) -> tuple[str, ...]:
        tags = [self._track_color_tag(track_index)]
        if self._track_is_soloed(track_index):
            tags.append("soloed")
        elif self._track_is_muted(track_index):
            tags.append("muted")
        return tuple(tags)

    def _set_track_mixer_controls_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        for name in (
            "track_mute_check",
            "track_solo_check",
            "track_volume_spin",
            "track_pan_spin",
            "track_pan_center_button",
            "track_color_button",
        ):
            if hasattr(self, name):
                getattr(self, name).configure(state=state)

    def _refresh_track_mixer_controls(self) -> None:
        if self.track_index is None:
            self.track_mute_var.set(False)
            self.track_solo_var.set(False)
            self.track_volume_var.set(100)
            self.track_pan_var.set(0)
            self._set_track_mixer_controls_enabled(False)
            return

        self._set_track_mixer_controls_enabled(True)
        self.track_mute_var.set(self._track_is_muted(self.track_index))
        self.track_solo_var.set(self._track_is_soloed(self.track_index))
        self.track_volume_var.set(self._track_volume(self.track_index))
        self.track_pan_var.set(self._track_pan(self.track_index))

    def _update_track_tree_row(self, track_index: int) -> None:
        if not hasattr(self, "track_tree") or not self.track_tree.exists(str(track_index)):
            return

        values = list(self.track_tree.item(str(track_index), "values"))
        if len(values) >= 9:
            values[1] = "■"
            values[2] = "M" if self._track_is_muted(track_index) else ""
            values[3] = "S" if self._track_is_soloed(track_index) else ""
            values[5] = f"{self._track_volume(track_index)}%"
            values[6] = self._track_pan_label(track_index)
            self.track_tree.item(
                str(track_index),
                values=values,
                tags=self._track_tree_tags(track_index),
            )

    def _selected_track_for_mixer(self) -> int | None:
        if self.track_index is not None:
            return self.track_index
        selection = self.track_tree.selection() if hasattr(self, "track_tree") else ()
        if not selection:
            return None
        try:
            return int(selection[0])
        except ValueError:
            return None

    def _set_track_mute(self, track_index: int, enabled: bool) -> None:
        old_enabled = self._track_is_muted(track_index)
        if enabled:
            self.track_mute_states[track_index] = True
        else:
            self.track_mute_states.pop(track_index, None)
        self._update_track_tree_row(track_index)
        self._refresh_track_mixer_controls()
        if enabled == old_enabled:
            return
        self._restart_playback_for_track_mixer_change()

    def _set_track_solo(self, track_index: int, enabled: bool) -> None:
        old_enabled = self._track_is_soloed(track_index)
        if enabled:
            self.track_solo_states[track_index] = True
        else:
            self.track_solo_states.pop(track_index, None)
        self._update_track_tree_row(track_index)
        self._refresh_track_mixer_controls()
        if enabled == old_enabled:
            return
        self._restart_playback_for_track_mixer_change()

    def _set_track_volume(self, track_index: int, percent: int) -> None:
        percent = max(0, min(200, int(percent)))
        old_percent = self._track_volume(track_index)
        if percent == 100:
            self.track_volume_percent.pop(track_index, None)
        else:
            self.track_volume_percent[track_index] = percent
        self.track_volume_var.set(percent)
        self._update_track_tree_row(track_index)
        if percent == old_percent:
            return
        self._restart_playback_for_track_mixer_change()

    def _set_track_pan(self, track_index: int, pan: int) -> None:
        pan = max(-64, min(63, int(pan)))
        old_pan = self._track_pan(track_index)
        if pan == 0:
            self.track_pan_values.pop(track_index, None)
        else:
            self.track_pan_values[track_index] = pan
        self.track_pan_var.set(pan)
        self._update_track_tree_row(track_index)
        if pan == old_pan:
            return
        self._restart_playback_for_track_mixer_change()

    def choose_selected_track_color(self) -> None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return

        _, color = colorchooser.askcolor(
            color=self._track_color(track_index),
            title="选择轨道颜色",
            parent=self.root,
        )
        if not color:
            return
        self.track_colors[track_index] = color
        self._update_track_tree_row(track_index)
        self._draw_piano_roll()
        self._set_status_and_log(f"轨道 {track_index} 颜色已更新")

    def _apply_selected_track_mute(self) -> None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return
        self._set_track_mute(track_index, self.track_mute_var.get())
        state = "静音" if self._track_is_muted(track_index) else "取消静音"
        self._set_status_and_log(f"轨道 {track_index} 已{state}")

    def _apply_selected_track_solo(self) -> None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return
        self._set_track_solo(track_index, self.track_solo_var.get())
        state = "独奏" if self._track_is_soloed(track_index) else "取消独奏"
        self._set_status_and_log(f"轨道 {track_index} 已{state}")

    def _apply_selected_track_volume(self, _event: tk.Event | None = None) -> str | None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return None
        try:
            percent = int(self.track_volume_var.get())
        except (tk.TclError, ValueError):
            percent = 100
        self._set_track_volume(track_index, percent)
        self._set_status_and_log(f"轨道 {track_index} 音量：{self._track_volume(track_index)}%")
        return "break"

    def reset_selected_track_volume(self) -> None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return
        self._set_track_volume(track_index, 100)
        self._set_status_and_log(f"轨道 {track_index} 音量已重置")

    def _apply_selected_track_pan(self, _event: tk.Event | None = None) -> str | None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return None
        try:
            pan = int(self.track_pan_var.get())
        except (tk.TclError, ValueError):
            pan = 0
        self._set_track_pan(track_index, pan)
        self._set_status_and_log(f"轨道 {track_index} 声像：{self._track_pan_label(track_index)}")
        return "break"

    def center_selected_track_pan(self) -> None:
        track_index = self._selected_track_for_mixer()
        if track_index is None:
            return
        self._set_track_pan(track_index, 0)
        self._set_status_and_log(f"轨道 {track_index} 声像已居中")

    def _on_track_tree_click(self, event: tk.Event) -> str | None:
        if self.track_tree.identify("region", event.x, event.y) != "cell":
            return None

        row_id = self.track_tree.identify_row(event.y)
        column_id = self.track_tree.identify_column(event.x)
        if not row_id or not column_id:
            return None

        columns = self.track_tree["columns"]
        column_index = int(column_id[1:]) - 1
        if column_index < 0 or column_index >= len(columns):
            return None

        column = columns[column_index]
        if column not in {"mute", "solo"}:
            return None

        track_index = int(row_id)
        if self.track_index != track_index:
            self.track_tree.selection_set(row_id)
            self.track_tree.focus(row_id)
            self._load_track(track_index)

        if column == "mute":
            self._set_track_mute(track_index, not self._track_is_muted(track_index))
            state = "静音" if self._track_is_muted(track_index) else "取消静音"
            self._set_status_and_log(f"轨道 {track_index} 已{state}")
        else:
            self._set_track_solo(track_index, not self._track_is_soloed(track_index))
            state = "独奏" if self._track_is_soloed(track_index) else "取消独奏"
            self._set_status_and_log(f"轨道 {track_index} 已{state}")
        return "break"

    def _restart_playback_for_track_mixer_change(self) -> None:
        if not self.playback or not self.playback.is_running() or self._stop_requested:
            return
        self._pending_resume_track_index = self.playback.track_index
        self._request_playback_stop("pause", "正在应用轨道控制")

    def _solo_track_indexes(self) -> tuple[int, ...]:
        return tuple(sorted(index for index, enabled in self.track_solo_states.items() if enabled))

    def _muted_track_indexes(self) -> tuple[int, ...]:
        return tuple(sorted(index for index, enabled in self.track_mute_states.items() if enabled))

    def _track_volume_pairs(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (index, self._track_volume(index))
            for index in sorted(self.track_volume_percent)
            if self._track_volume(index) != 100
        )

    def _track_pan_pairs(self) -> tuple[tuple[int, int], ...]:
        return tuple(
            (index, self._track_pan_cc(index))
            for index in sorted(self.track_pan_values)
            if self._track_pan(index) != 0
        )

    def _track_has_note_events(self, track_index: int) -> bool:
        if not self.editor or not 0 <= track_index < len(self.editor.midi.tracks):
            return False
        return any(
            msg.type == "note_on" and getattr(msg, "velocity", 0) > 0
            for msg in self.editor.midi.tracks[track_index]
        )

    def _effective_playback_track_indexes(self, track_index: int | None) -> list[int]:
        if not self.editor:
            return []
        if track_index is not None:
            return [track_index] if 0 <= track_index < len(self.editor.midi.tracks) else []

        if self.include_silent_control_tracks_var.get():
            candidates = set(range(len(self.editor.midi.tracks)))
        else:
            candidates = {
                index
                for index in range(len(self.editor.midi.tracks))
                if self._track_has_note_events(index)
            }

        solo = set(self._solo_track_indexes())
        if solo:
            candidates &= solo
        else:
            candidates -= set(self._muted_track_indexes())
        return sorted(candidates)

    def _show_reference_tracks(self) -> bool:
        if not hasattr(self, "show_reference_tracks_var"):
            return False
        try:
            return bool(self.show_reference_tracks_var.get())
        except tk.TclError:
            return False

    def _build_note_view_index(
        self, notes: list[MidiNote]
    ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        starts = sorted((note.start, index) for index, note in enumerate(notes))
        ends = sorted((note.end, index) for index, note in enumerate(notes))
        return starts, ends

    def _current_note_view_index(
        self,
    ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        if self._note_view_index is None or len(self._note_view_index[0]) != len(self.notes):
            self._note_view_index = self._build_note_view_index(self.notes)
        return self._note_view_index

    def _reference_note_view_index(
        self, track_index: int, notes: list[MidiNote]
    ) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
        cached = self._reference_note_view_indexes.get(track_index)
        if cached is None or len(cached[0]) != len(notes):
            cached = self._build_note_view_index(notes)
            self._reference_note_view_indexes[track_index] = cached
        return cached

    def _visible_indexes_from_note_index(
        self,
        notes: list[MidiNote],
        note_index: tuple[list[tuple[int, int]], list[tuple[int, int]]],
        visible_start: int,
        visible_end: int,
    ) -> list[int]:
        if not notes or visible_end < visible_start:
            return []

        starts, ends = note_index
        start_limit = bisect_right(starts, (visible_end, len(notes)))
        end_offset = bisect_left(ends, (visible_start, -1))
        start_count = start_limit
        end_count = len(ends) - end_offset

        if start_count <= end_count:
            indexes = [
                index
                for _, index in starts[:start_limit]
                if 0 <= index < len(notes) and notes[index].end >= visible_start
            ]
        else:
            indexes = [
                index
                for _, index in ends[end_offset:]
                if 0 <= index < len(notes) and notes[index].start <= visible_end
            ]
        return sorted(indexes)

    def _visible_note_indexes(self, visible_start: int, visible_end: int) -> list[int]:
        return self._visible_indexes_from_note_index(
            self.notes,
            self._current_note_view_index(),
            visible_start,
            visible_end,
        )

    def _current_notes_max_tick(self) -> int:
        _, ends = self._current_note_view_index()
        return ends[-1][0] if ends else 0

    def _track_notes_for_reference(self, track_index: int) -> list[MidiNote]:
        if not self.editor:
            return []
        if track_index == self.track_index:
            return self.notes
        if track_index not in self.reference_notes_cache:
            self.reference_notes_cache[track_index] = [
                MidiNote(**vars(note)) for note in self.editor.get_notes(track_index)
            ]
            self._reference_note_view_indexes.pop(track_index, None)
        return self.reference_notes_cache[track_index]

    def _reference_notes_max_tick(self) -> int:
        if (
            not self._show_reference_tracks()
            or not self.editor
            or self.track_index is None
        ):
            return 0

        max_tick = 0
        for index in range(len(self.editor.midi.tracks)):
            if index == self.track_index:
                continue
            notes = self._track_notes_for_reference(index)
            _, ends = self._reference_note_view_index(index, notes)
            if ends:
                max_tick = max(max_tick, ends[-1][0])
        return max_tick

    def _reference_notes_for_display(
        self, visible_start: int, visible_end: int
    ) -> list[tuple[int, MidiNote]]:
        if (
            not self._show_reference_tracks()
            or not self.editor
            or self.track_index is None
        ):
            return []

        reference_notes: list[tuple[int, MidiNote]] = []
        for index in range(len(self.editor.midi.tracks)):
            if index == self.track_index:
                continue
            notes = self._track_notes_for_reference(index)
            view_index = self._reference_note_view_index(index, notes)
            reference_notes.extend(
                (index, notes[note_index])
                for note_index in self._visible_indexes_from_note_index(
                    notes,
                    view_index,
                    visible_start,
                    visible_end,
                )
            )
        return reference_notes

    def _draw_reference_notes(self, reference_notes: list[tuple[int, MidiNote]]) -> None:
        if not reference_notes:
            return

        for track_index, note in reference_notes:
            x1, y1, x2, y2 = self._note_canvas_coords(note)
            self.canvas.create_rectangle(
                x1,
                y1 + 1,
                x2,
                y2 - 1,
                fill=self._track_color(track_index),
                outline=self._track_color_outline(track_index),
                stipple="gray50",
                tags=("reference-note", f"reference-track-{track_index}", "notes-layer"),
            )

    def _refresh_tracks(self, keep_selection: bool = False) -> None:
        previous = self.track_index if keep_selection else None
        for row in self.track_tree.get_children():
            self.track_tree.delete(row)

        if not self.editor:
            self._refresh_track_mixer_controls()
            return

        for index, name in self.editor.list_tracks():
            info = self.editor.get_track_info(index)
            self.track_tree.insert(
                "",
                tk.END,
                iid=str(index),
                values=(
                    index,
                    "■",
                    "M" if self._track_is_muted(index) else "",
                    "S" if self._track_is_soloed(index) else "",
                    name,
                    f"{self._track_volume(index)}%",
                    self._track_pan_label(index),
                    info["messages"],
                    info["note_on"],
                ),
                tags=self._track_tree_tags(index),
            )

        if previous is not None and self.track_tree.exists(str(previous)):
            self.track_tree.selection_set(str(previous))
            self.track_tree.focus(str(previous))

    def _load_track(self, track_index: int) -> None:
        if not self.editor:
            return

        if self.track_index is not None and self.track_index != track_index and self.track_dirty:
            self._commit_notes_to_editor(mark_dirty=True)

        self.track_index = track_index
        self.notes = [MidiNote(**vars(note)) for note in self.editor.get_notes(track_index)]
        self._invalidate_note_view_index()
        self._set_note_selection(set())
        self.track_dirty = False
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_program_controls()
        self._refresh_track_mixer_controls()

        name = self.editor.list_tracks()[track_index][1]
        self._set_status_and_log(f"轨道 {track_index}: {name}（{len(self.notes)} 个音符）")

    def _on_track_selected(self, _event: tk.Event) -> None:
        selection = self.track_tree.selection()
        if not selection:
            return
        self._load_track(int(selection[0]))

    def _refresh_messages(self) -> None:
        for row in self.message_tree.get_children():
            self.message_tree.delete(row)

        if not self.editor or self.track_index is None:
            return

        absolute_time = 0
        for index, msg in enumerate(self.editor.list_messages(self.track_index)):
            absolute_time += msg.time
            data = self._message_summary(msg)
            self.message_tree.insert(
                "",
                tk.END,
                values=(
                    index,
                    self._format_tick_position(absolute_time),
                    self._format_tick_time(absolute_time),
                    msg.type,
                    data,
                ),
            )

    def _message_summary(self, msg) -> str:
        if msg.type == "set_tempo":
            bpm = self._format_bpm_value(float(tempo2bpm(msg.tempo)))
            return f"bpm={bpm} tempo={msg.tempo}"
        if msg.type == "time_signature":
            return f"拍号={msg.numerator}/{msg.denominator}"
        if msg.type == "program_change":
            return f"channel={msg.channel + 1} program={msg.program} {GM_PROGRAM_NAMES[msg.program]}"

        fields = []
        for name in ("note", "velocity", "channel", "program", "control", "value", "tempo"):
            if hasattr(msg, name):
                fields.append(f"{name}={getattr(msg, name)}")
        if not fields and hasattr(msg, "name"):
            fields.append(f"name={msg.name}")
        return " ".join(fields)

    def _draw_empty_canvas(self) -> None:
        self.canvas.delete("all")
        win_width = max(1000, self.canvas.winfo_width())
        win_height = max(600, self.canvas.winfo_height())
        self.canvas.configure(scrollregion=(0, 0, win_width, win_height))
        self._overview_total_ticks = 1
        self.canvas.create_text(
            win_width / 2,
            win_height / 2,
            text="打开 MIDI 文件开始编辑",
            fill="#6b7280",
            font=("Segoe UI", 16),
        )
        self._redraw_overview()

    def _overview_bounds(self) -> tuple[float, float, float, float]:
        if not hasattr(self, "overview_canvas"):
            return 8.0, 5.0, 200.0, float(OVERVIEW_HEIGHT - 6)
        width = max(1, self.overview_canvas.winfo_width())
        height = max(1, self.overview_canvas.winfo_height())
        pad_x = 8.0
        pad_y = 5.0
        return (
            pad_x,
            pad_y,
            max(pad_x + 1.0, width - pad_x),
            max(pad_y + 1.0, height - pad_y),
        )

    def _overview_x_for_tick(self, tick: int | float) -> float:
        left, _, right, _ = self._overview_bounds()
        total_ticks = max(1, int(self._overview_total_ticks))
        ratio = max(0.0, min(1.0, float(tick) / total_ticks))
        return left + ratio * max(1.0, right - left)

    def _overview_tick_for_x(self, x: float) -> int:
        left, _, right, _ = self._overview_bounds()
        total_ticks = max(1, int(self._overview_total_ticks))
        ratio = (float(x) - left) / max(1.0, right - left)
        return max(0, min(total_ticks, int(round(ratio * total_ticks))))

    def _overview_y_for_pitch(self, pitch: int) -> float:
        _, top, _, bottom = self._overview_bounds()
        ratio = (127 - max(0, min(127, int(pitch)))) / 127
        return top + ratio * max(1.0, bottom - top)

    def _redraw_overview(self) -> None:
        if not hasattr(self, "overview_canvas"):
            return

        overview = self.overview_canvas
        overview.delete("all")
        width = max(1, overview.winfo_width())
        height = max(1, overview.winfo_height())
        left, top, right, bottom = self._overview_bounds()
        overview.create_rectangle(
            0,
            0,
            width,
            height,
            fill="#f8fafc",
            outline="#cbd5e1",
            tags=("overview-bg",),
        )
        overview.create_rectangle(
            left,
            top,
            right,
            bottom,
            fill="#ffffff",
            outline="#e2e8f0",
            tags=("overview-bg",),
        )

        if not self.editor or self.track_index is None:
            return

        for pitch in (24, 36, 48, 60, 72, 84, 96):
            y = self._overview_y_for_pitch(pitch)
            overview.create_line(left, y, right, y, fill="#f1f5f9", tags=("overview-bg",))

        loop_bounds = self._loop_bounds_for_display()
        if loop_bounds is not None:
            loop_start, loop_end = loop_bounds
            x1 = self._overview_x_for_tick(loop_start)
            x2 = self._overview_x_for_tick(loop_end)
            if x2 > x1:
                overview.create_rectangle(
                    x1,
                    top,
                    x2,
                    bottom,
                    fill="#fef3c7",
                    outline="#f59e0b",
                    tags=("overview-notes",),
                )

        self._draw_overview_notes()
        self._redraw_overview_viewport()

    def _draw_overview_notes(self) -> None:
        if not self.notes or not hasattr(self, "overview_canvas"):
            return

        overview = self.overview_canvas
        left, top, right, bottom = self._overview_bounds()
        note_count = len(self.notes)
        detail_limit = max(600, int((right - left) * 4))
        track_index = self.track_index if self.track_index is not None else 0
        fill = self._track_color(track_index)
        selected_fill = "#f59e0b"
        muted_fill = "#94a3b8"

        if note_count <= detail_limit:
            for index, note in enumerate(self.notes):
                x1 = self._overview_x_for_tick(note.start)
                x2 = max(x1 + 1.0, self._overview_x_for_tick(note.end))
                y = self._overview_y_for_pitch(note.note)
                color = (
                    muted_fill
                    if note.muted
                    else selected_fill
                    if index in self.selected_note_indexes
                    else fill
                )
                overview.create_rectangle(
                    x1,
                    max(top, y - 1.4),
                    x2,
                    min(bottom, y + 1.4),
                    fill=color,
                    outline="",
                    tags=("overview-notes",),
                )
            return

        bins: dict[int, list[float]] = {}
        for note in self.notes:
            x = int(round(self._overview_x_for_tick(note.start)))
            y = self._overview_y_for_pitch(note.note)
            if x not in bins:
                bins[x] = [y, y]
            else:
                bins[x][0] = min(bins[x][0], y)
                bins[x][1] = max(bins[x][1], y)

        for x, (y1, y2) in bins.items():
            overview.create_line(
                x,
                max(top, y1 - 1),
                x,
                min(bottom, max(y2 + 1, y1 + 2)),
                fill=fill,
                width=1,
                tags=("overview-notes",),
            )

    def _redraw_overview_viewport(self) -> None:
        if not hasattr(self, "overview_canvas"):
            return

        overview = self.overview_canvas
        overview.delete("overview-dynamic")
        if not self.editor or self.track_index is None:
            return

        left, top, right, bottom = self._overview_bounds()
        try:
            view_left = self.canvas.canvasx(0)
            view_right = self.canvas.canvasx(max(1, self.canvas.winfo_width()))
        except tk.TclError:
            return

        tick_left = max(0, self._x_to_tick(view_left))
        tick_right = max(tick_left, self._x_to_tick(view_right))
        x1 = max(left, min(right, self._overview_x_for_tick(tick_left)))
        x2 = min(right, self._overview_x_for_tick(tick_right))
        if x2 - x1 < 4.0:
            x1 = max(left, min(x1, right - 4.0))
            x2 = min(right, x1 + 4.0)
        overview.create_rectangle(
            x1,
            top,
            x2,
            bottom,
            fill="",
            outline="#2563eb",
            width=2,
            tags=("overview-dynamic",),
        )

        playhead_x = self._overview_x_for_tick(self.playhead_tick)
        if left <= playhead_x <= right:
            overview.create_line(
                playhead_x,
                top - 2,
                playhead_x,
                bottom + 2,
                fill="#dc2626",
                width=2,
                tags=("overview-dynamic",),
            )

    def _scroll_overview_to_x(self, x: float) -> None:
        if not self.editor or self.track_index is None:
            return
        self._center_canvas_on_tick(self._overview_tick_for_x(x))
        self.canvas.focus_set()

    def _on_overview_press(self, event: tk.Event) -> str:
        self._overview_dragging = True
        self._scroll_overview_to_x(event.x)
        return "break"

    def _on_overview_drag(self, event: tk.Event) -> str:
        if self._overview_dragging:
            self._scroll_overview_to_x(event.x)
        return "break"

    def _on_overview_release(self, _event: tk.Event) -> str:
        self._overview_dragging = False
        return "break"

    def _visible_tick_range(self) -> tuple[int, int]:
        """返回当前视口中可见的 tick 范围（含缓冲区），用于裁剪屏幕外的音符。"""
        try:
            left_canvasx = self.canvas.canvasx(0)
            right_canvasx = self.canvas.canvasx(max(1, self.canvas.winfo_width()))
        except tk.TclError:
            return 0, 0

        pp_tick = self.pixels_per_tick
        if pp_tick <= 0:
            return 0, 0

        start_tick = int((left_canvasx - PIANO_WIDTH) / pp_tick)
        end_tick = int((right_canvasx - PIANO_WIDTH) / pp_tick)
        # 1 小节缓冲区
        ticks_per_bar, _ = self._ticks_per_bar_and_beat(0)
        buffer = max(ticks_per_bar, 480)
        return max(0, start_tick - buffer), end_tick + buffer

    def _visible_canvas_bounds(self) -> tuple[float, float, float, float]:
        try:
            left = self.canvas.canvasx(0)
            top = self.canvas.canvasy(0)
            right = self.canvas.canvasx(max(1, self.canvas.winfo_width()))
            bottom = self.canvas.canvasy(max(1, self.canvas.winfo_height()))
        except tk.TclError:
            return 0.0, 0.0, 1000.0, float(self._canvas_content_height())

        try:
            sx1, sy1, sx2, sy2 = [
                float(value) for value in self.canvas.cget("scrollregion").split()
            ]
        except ValueError:
            sx1, sy1 = 0.0, 0.0
            sx2 = max(1000.0, right)
            sy2 = max(float(self._canvas_content_height()), bottom)

        pad_x = max(160.0, self.canvas.winfo_width() * 0.2)
        pad_y = max(80.0, self.canvas.winfo_height() * 0.15)
        return (
            max(sx1, left - pad_x),
            max(sy1, top - pad_y),
            min(sx2, right + pad_x),
            min(sy2, bottom + pad_y),
        )

    def _on_canvas_configure(self, event: tk.Event) -> None:
        try:
            x1, y1, x2, y2 = [float(value) for value in self.canvas.cget("scrollregion").split()]
            # 如果画布当前尺寸超出了之前绘制的内部区域，触发重新绘制以填满空白
            if event.width > (x2 - x1) or event.height > (y2 - y1):
                self._draw_piano_roll()
                return
        except ValueError:
            pass
        self._redraw_visible_layers()
        
    def _draw_piano_roll(self) -> None:
        self.canvas.delete("all")
        if not self.editor or self.track_index is None:
            self._draw_empty_canvas()
            return
        tempo_ticks = [event_tick for event_tick, _, _, _ in self._tempo_events()]
        program_ticks = [event_tick for event_tick, _, _ in self._program_events()]
        time_signature_ticks = [event_tick for event_tick, _, _ in self._time_signature_events()]
        controller_ticks = [event_tick for event_tick, _, _ in self._controller_lane_events()]
        reference_max_tick = self._reference_notes_max_tick()
        loop_bounds = self._loop_bounds_for_display()
        loop_ticks = list(loop_bounds) if loop_bounds else []
        ticks_per_bar, _ = self._ticks_per_bar_and_beat(0)
        max_tick = max(
            [self._current_notes_max_tick()]
            + [reference_max_tick]
            + tempo_ticks
            + program_ticks
            + time_signature_ticks
            + controller_ticks
            + loop_ticks
            + [ticks_per_bar, self.playhead_tick]
        )
        win_width = max(1, self.canvas.winfo_width())
        win_height = max(1, self.canvas.winfo_height())
        width = max(max(1000, win_width), int(max_tick * self.pixels_per_tick) + PIANO_WIDTH + 240)
        height = max(win_height, self._canvas_content_height())
        self.canvas.configure(scrollregion=(0, 0, width, height))
        self._overview_total_ticks = max(1, int(max_tick))
        self._redraw_overview()
        self._redraw_visible_layers()
        return

    def _redraw_visible_layers(self) -> None:
        self._redraw_view_layer()
        self._redraw_note_layer()
        self._redraw_overview_viewport()

    def _redraw_view_layer(self) -> None:
        self.canvas.delete("view-layer")
        if not self.editor or self.track_index is None:
            return

        try:
            _, _, width, height = [
                float(value) for value in self.canvas.cget("scrollregion").split()
            ]
        except ValueError:
            width = max(1000.0, float(self.canvas.winfo_width()))
            height = max(float(self.canvas.winfo_height()), float(self._canvas_content_height()))

        left, top, right, bottom = self._visible_canvas_bounds()
        left = max(0.0, left)
        right = max(left + 1.0, min(width, right))

        self.canvas.create_rectangle(
            left,
            0,
            right,
            TEMPO_RULER_HEIGHT,
            fill="#f8fafc",
            outline="#cbd5e1",
            tags=("view-layer",),
        )
        self._draw_ruler_row_separators(left, right, tags=("view-layer",))

        pitch_top = max(TEMPO_RULER_HEIGHT, top - PITCH_HEIGHT)
        pitch_bottom = min(self._pitch_area_bottom(), bottom + PITCH_HEIGHT)
        for pitch in range(128):
            y = self._pitch_to_y(pitch)
            if y + PITCH_HEIGHT < pitch_top or y > pitch_bottom:
                continue
            fill = "#f7f7f7" if pitch % 12 in (1, 3, 6, 8, 10) else "#ffffff"
            if pitch % 12 == 0:
                fill = "#eef4ff"
            self.canvas.create_rectangle(
                left,
                y,
                right,
                y + PITCH_HEIGHT,
                fill=fill,
                outline="",
                tags=("view-layer",),
            )
            if pitch % 12 == 0:
                self.canvas.create_line(
                    left,
                    y,
                    right,
                    y,
                    fill="#c7d2fe",
                    tags=("view-layer",),
                )

        start_tick = max(0, self._x_to_tick(left))
        end_tick = max(start_tick, self._x_to_tick(right))
        line_top = 0
        line_bottom = height
        grid_step = self._snap_ticks()
        if grid_step is not None:
            first_tick = max(0, (start_tick // grid_step) * grid_step)
            for tick in range(first_tick, end_tick + grid_step, grid_step):
                x = self._tick_to_x(tick)
                if x < left or x > right:
                    continue
                self.canvas.create_line(
                    x,
                    line_top,
                    x,
                    line_bottom,
                    fill="#e5e7eb",
                    width=1,
                    tags=("view-layer",),
                )

        for tick in self._beat_grid_ticks(start_tick, end_tick):
            x = self._tick_to_x(tick)
            if x < left or x > right:
                continue
            self.canvas.create_line(
                x,
                line_top,
                x,
                line_bottom,
                fill="#cbd5e1",
                width=1,
                tags=("view-layer",),
            )
            self.canvas.create_text(
                x + 3,
                TEMPO_RULER_HEIGHT - 7,
                text=self._format_tick_position(tick, include_subtick=False),
                anchor=tk.W,
                fill="#64748b",
                font=("Segoe UI", 8),
                tags=("view-layer",),
            )

        self._draw_loop_range(height, left=left, right=right, tags=("view-layer",))
        self._draw_tempo_ruler(width, left=left, right=right, tags=("view-layer",))
        self._draw_program_ruler(width, left=left, right=right, tags=("view-layer",))
        self._draw_time_signature_ruler(width, left=left, right=right, tags=("view-layer",))

    def _redraw_note_layer(self) -> None:
        """增量更新：只重绘可见范围内的音符、力度条/控制器条、播放头，跳过钢琴键/网格等背景。

        拖拽/滚动期间调用，避免全量 ``_draw_piano_roll`` 的 ``delete("all")``+全重绘。
        """
        self.canvas.delete("notes-layer")
        if not self.editor or self.track_index is None:
            return

        visible_start, visible_end = self._visible_tick_range()
        self._draw_reference_notes(self._reference_notes_for_display(visible_start, visible_end))
        for index in self._visible_note_indexes(visible_start, visible_end):
            note = self.notes[index]
            x1, y1, x2, y2 = self._note_canvas_coords(note)
            fill, outline = self._note_canvas_style(index)
            self.canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=fill,
                outline=outline,
                tags=("note", f"note-{index}", "notes-layer"),
            )

        try:
            _, y1, _, y2 = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            y1, y2 = 0.0, float(self._canvas_content_height())
        start_x = self._tick_to_x(self.playhead_tick)
        self.canvas.create_line(
            start_x,
            y1,
            start_x,
            y2,
            fill="#dc2626",
            width=2,
            tags=("playhead", "notes-layer"),
        )
        # 力度条/控制器条 + 粘性面板通过 sticky tag 重绘
        self._draw_sticky_overlays()

    def _raise_canvas_layers(self) -> None:
        """Keep canvas layers in a consistent DAW-like order."""
        for tag in (
            "view-layer",
            "reference-note",
            "notes-layer",
            "note",
            "playhead",
            "sticky_bg",
            "sticky",
            "selection-box",
        ):
            if self.canvas.find_withtag(tag):
                self.canvas.tag_raise(tag)

    def _draw_ruler_row_separators(
        self,
        left: float,
        right: float,
        *,
        top: float = 0,
        tags: tuple[str, ...] = (),
    ) -> None:
        for offset in (21, 39, TEMPO_RULER_HEIGHT):
            self.canvas.create_line(
                left,
                top + offset,
                right,
                top + offset,
                fill="#e2e8f0",
                tags=tags,
            )
        self.canvas.create_line(
            left + PIANO_WIDTH,
            top,
            left + PIANO_WIDTH,
            top + TEMPO_RULER_HEIGHT,
            fill="#cbd5e1",
            tags=tags,
        )

    def _draw_tempo_ruler(
        self,
        width: float,
        *,
        left: float = 0.0,
        right: float | None = None,
        tags: tuple[str, ...] = (),
    ) -> None:
        tempo_events = self._tempo_events()
        if tempo_events:
            marker_events = tempo_events
        else:
            marker_events = [(0, 0, 0, MetaMessage("set_tempo", tempo=500000, time=0))]

        right = width if right is None else right
        last_label_x = -1000.0
        for event_tick, _, _, msg in marker_events:
            x = self._tick_to_x(event_tick)
            if x < left or x > right:
                continue
            bpm = self._format_bpm_value(float(tempo2bpm(msg.tempo)))
            self.canvas.create_line(
                x,
                0,
                x,
                20,
                fill="#0f766e",
                width=2,
                tags=tags,
            )
            self.canvas.create_polygon(
                x,
                8,
                x + 5,
                14,
                x,
                20,
                max(PIANO_WIDTH, x - 5),
                14,
                fill="#0f766e",
                outline="",
                tags=tags,
            )

            if x - last_label_x >= 54:
                label_x = min(max(x + 7, max(PIANO_WIDTH + 4, left + 4)), right - 44)
                self.canvas.create_text(
                    label_x,
                    10,
                    text=f"{bpm} BPM",
                    anchor=tk.W,
                    fill="#0f766e",
                    font=("Segoe UI", 8),
                    tags=tags,
                )
                last_label_x = x

    def _program_events(self) -> list[tuple[int, int, Message]]:
        if not self.editor or self.track_index is None:
            return []

        cache_key = self.track_index
        if (
            self._meta_cache_valid
            and hasattr(self, "_cached_program_events")
            and getattr(self, "_cached_program_events_key", None) == cache_key
        ):
            return self._cached_program_events

        events = []
        absolute_tick = 0
        for order, msg in enumerate(self.editor.midi.tracks[self.track_index]):
            absolute_tick += msg.time
            if msg.type == "program_change":
                events.append((absolute_tick, order, msg))
        self._cached_program_events = events
        self._cached_program_events_key = cache_key
        self._meta_cache_valid = True
        return events

    def _controller_lane_events(self) -> list[tuple[int, int, Message]]:
        control = self._controller_lane_control()
        if (
            control is None
            or not self.editor
            or self.track_index is None
            or not 0 <= self.track_index < len(self.editor.midi.tracks)
        ):
            return []

        channels = set(self._controller_lane_channels())
        cache_key = (self.track_index, control, tuple(sorted(channels)))
        if (
            self._meta_cache_valid
            and hasattr(self, "_cached_controller_events")
            and getattr(self, "_cached_controller_events_key", None) == cache_key
        ):
            return self._cached_controller_events

        events: list[tuple[int, int, Message]] = []
        absolute_tick = 0
        for order, msg in enumerate(self.editor.midi.tracks[self.track_index]):
            absolute_tick += msg.time
            if (
                msg.type == "control_change"
                and msg.control == control
                and msg.channel in channels
            ):
                events.append((absolute_tick, order, msg))
        self._cached_controller_events = events
        self._cached_controller_events_key = cache_key
        self._meta_cache_valid = True
        return events

    def _draw_program_ruler(
        self,
        width: float,
        *,
        left: float = 0.0,
        right: float | None = None,
        tags: tuple[str, ...] = (),
    ) -> None:
        events = self._program_events()
        right = width if right is None else right
        last_label_x = -1000.0

        for event_tick, _, msg in events:
            x = self._tick_to_x(event_tick)
            if x < left or x > right:
                continue
            name = GM_PROGRAM_NAMES[msg.program]
            label = f"Ch{msg.channel + 1} {name}"
            self.canvas.create_line(
                x,
                21,
                x,
                38,
                fill="#7c3aed",
                width=2,
                tags=tags,
            )
            self.canvas.create_polygon(
                x,
                24,
                x + 5,
                30,
                x,
                36,
                max(PIANO_WIDTH, x - 5),
                30,
                fill="#7c3aed",
                outline="",
                tags=tags,
            )

            if x - last_label_x >= 76:
                label_x = min(max(x + 7, max(PIANO_WIDTH + 4, left + 4)), right - 120)
                self.canvas.create_text(
                    label_x,
                    28,
                    text=label,
                    anchor=tk.W,
                    fill="#6d28d9",
                    font=("Segoe UI", 8),
                    tags=tags,
                )
                last_label_x = x

    def _draw_time_signature_ruler(
        self,
        width: float,
        *,
        left: float = 0.0,
        right: float | None = None,
        tags: tuple[str, ...] = (),
    ) -> None:
        events = self._time_signature_events()
        right = width if right is None else right
        last_label_x = -1000.0

        for event_tick, numerator, denominator in events:
            x = self._tick_to_x(event_tick)
            if x < left or x > right:
                continue
            label = f"{numerator}/{denominator}"
            self.canvas.create_line(
                x,
                39,
                x,
                TEMPO_RULER_HEIGHT,
                fill="#d97706",
                width=2,
                tags=tags,
            )
            self.canvas.create_polygon(
                x,
                42,
                x + 5,
                48,
                x,
                54,
                max(PIANO_WIDTH, x - 5),
                48,
                fill="#d97706",
                outline="",
                tags=tags,
            )

            if x - last_label_x >= 54:
                label_x = min(max(x + 7, max(PIANO_WIDTH + 4, left + 4)), right - 44)
                self.canvas.create_text(
                    label_x,
                    46,
                    text=label,
                    anchor=tk.W,
                    fill="#b45309",
                    font=("Segoe UI", 8),
                    tags=tags,
                )
                last_label_x = x

    def _draw_sticky_overlays(self) -> None:
        """重绘全部粘性面板（背景矩形用 coords 复用，内容覆盖层删重建）"""
        if not self.editor or self.track_index is None:
            return

        left = self.canvas.canvasx(0)
        top = self.canvas.canvasy(0)
        right = self.canvas.canvasx(max(1, self.canvas.winfo_width()))
        bottom = self.canvas.canvasy(max(1, self.canvas.winfo_height()))
        width = max(1, right - left)

        # 背景矩形：复用已有项（coords 移动），避免每帧 delete+recreate
        bg = self.canvas.find_withtag("sticky_bg")
        if len(bg) >= 3:
            self.canvas.coords(bg[0], left, top, right, top + TEMPO_RULER_HEIGHT)
            self.canvas.coords(bg[1], left, top + TEMPO_RULER_HEIGHT, left + PIANO_WIDTH, bottom)
            self.canvas.coords(bg[2], left, top, left + PIANO_WIDTH, top + TEMPO_RULER_HEIGHT)
        else:
            self.canvas.delete("sticky_bg")
            self.canvas.create_rectangle(
                left, top, right, top + TEMPO_RULER_HEIGHT,
                fill="#f8fafc", outline="#cbd5e1",
                tags=("sticky_bg",),
            )
            self.canvas.create_rectangle(
                left, top + TEMPO_RULER_HEIGHT, left + PIANO_WIDTH, bottom,
                fill="#f3f4f6", outline="#d1d5db",
                tags=("sticky_bg",),
            )
            self.canvas.create_rectangle(
                left, top, left + PIANO_WIDTH, top + TEMPO_RULER_HEIGHT,
                fill="#f3f4f6", outline="#cbd5e1",
                tags=("sticky_bg",),
            )

        # 内容覆盖层：完全重绘（不含 sticky_bg）
        self.canvas.delete("sticky")
        self._draw_sticky_grid_labels(left, top, right)
        self._draw_ruler_row_separators(left, right, top=top, tags=("sticky",))
        self._draw_sticky_loop_range(left, top, right, width)
        self._draw_sticky_tempo_markers(left, top, right, width)
        self._draw_sticky_program_markers(left, top, right, width)
        self._draw_sticky_time_signature_markers(left, top, right, width)
        self._draw_sticky_pitch_labels(left, top, bottom)
        self._draw_sticky_velocity_lane(left, top, right, bottom)
        self._raise_canvas_layers()

    def _schedule_sticky_overlays(self) -> None:
        """节流：首次立即绘制，之后 16ms 内只标记，到期若还有请求再绘一次"""
        if self._sticky_redraw_after_id is not None:
            # 在节流窗口内 — 只标记需要重绘
            self._sticky_redraw_needed = True
            return
        # 首次调用 — 立即绘制
        self._sticky_redraw_needed = False
        self._draw_sticky_overlays()
        # 安排尾缘重绘
        self._sticky_redraw_after_id = self.root.after(16, self._flush_sticky_overlays)

    def _flush_sticky_overlays(self) -> None:
        """节流窗口到期：若期间有新请求则重绘一次"""
        self._sticky_redraw_after_id = None
        if self._sticky_redraw_needed:
            self._sticky_redraw_needed = False
            self._draw_sticky_overlays()

    def _draw_loop_range(
        self,
        height: float,
        *,
        left: float = 0.0,
        right: float | None = None,
        tags: tuple[str, ...] = (),
    ) -> None:
        loop_bounds = self._loop_bounds_for_display()
        if loop_bounds is None:
            return

        start, end = loop_bounds
        x1 = self._tick_to_x(start)
        x2 = self._tick_to_x(end)
        right = x2 if right is None else right
        visible_left = max(x1, left)
        visible_right = min(x2, right)
        endpoint_visible = left <= x1 <= right or left <= x2 <= right
        if visible_right < visible_left and not endpoint_visible:
            return
        enabled = bool(self.loop_enabled_var.get())
        fill = "#fef3c7" if enabled else "#f1f5f9"
        outline = "#f59e0b" if enabled else "#94a3b8"
        dash = None if enabled else (4, 3)

        if visible_right > visible_left:
            self.canvas.create_rectangle(
                visible_left,
                0,
                visible_right,
                TEMPO_RULER_HEIGHT,
                fill=fill,
                outline=outline,
                dash=dash,
                tags=tags,
        )
        for x in (x1, x2):
            if left <= x <= right:
                self.canvas.create_line(
                    x,
                    0,
                    x,
                    height,
                    fill=outline,
                    width=2,
                    dash=dash,
                    tags=tags,
                )

        label = "循环" if enabled else "循环(关)"
        label_x = max(visible_left + 6, left + 6)
        if visible_right - label_x >= 42:
            self.canvas.create_text(
                label_x,
                18,
                text=label,
                anchor=tk.W,
                fill="#92400e" if enabled else "#64748b",
                font=("Segoe UI", 8),
                tags=tags,
            )

    def _draw_sticky_loop_range(self, left: float, top: float, right: float, width: float) -> None:
        loop_bounds = self._loop_bounds_for_display()
        if loop_bounds is None:
            return

        start, end = loop_bounds
        x1 = self._tick_to_x(start)
        x2 = self._tick_to_x(end)
        visible_left = max(x1, left + PIANO_WIDTH)
        visible_right = min(x2, right)
        if visible_right < visible_left and not (left + PIANO_WIDTH <= x1 <= right or left + PIANO_WIDTH <= x2 <= right):
            return

        enabled = bool(self.loop_enabled_var.get())
        fill = "#fef3c7" if enabled else "#f1f5f9"
        outline = "#f59e0b" if enabled else "#94a3b8"
        dash = None if enabled else (4, 3)

        if visible_right > visible_left:
            self.canvas.create_rectangle(
                visible_left,
                top,
                visible_right,
                top + TEMPO_RULER_HEIGHT,
                fill=fill,
                outline=outline,
                dash=dash,
                tags=("sticky",),
            )

        for x in (x1, x2):
            if left + PIANO_WIDTH <= x <= right:
                self.canvas.create_line(
                    x,
                    top,
                    x,
                    top + TEMPO_RULER_HEIGHT,
                    fill=outline,
                    width=2,
                    dash=dash,
                    tags=("sticky",),
                )

        label_x = max(visible_left + 6, left + PIANO_WIDTH + 6)
        if visible_right - label_x >= 42:
            self.canvas.create_text(
                label_x,
                top + 18,
                text="循环" if enabled else "循环(关)",
                anchor=tk.W,
                fill="#92400e" if enabled else "#64748b",
                font=("Segoe UI", 8),
                tags=("sticky",),
            )

    def _draw_sticky_grid_labels(self, left: float, top: float, right: float) -> None:
        start_tick = max(0, int((left - PIANO_WIDTH) / self.pixels_per_tick))
        end_tick = max(start_tick, int((right - PIANO_WIDTH) / self.pixels_per_tick))

        for tick in self._beat_grid_ticks(start_tick, end_tick):
            x = self._tick_to_x(tick)
            if x < left + PIANO_WIDTH or x > right:
                continue
            self.canvas.create_line(
                x,
                top,
                x,
                top + TEMPO_RULER_HEIGHT,
                fill="#cbd5e1",
                tags=("sticky",),
            )
            self.canvas.create_text(
                x + 3,
                top + TEMPO_RULER_HEIGHT - 7,
                text=self._format_tick_position(tick, include_subtick=False),
                anchor=tk.W,
                fill="#64748b",
                font=("Segoe UI", 8),
                tags=("sticky",),
            )

    def _draw_sticky_tempo_markers(
        self,
        left: float,
        top: float,
        right: float,
        width: float,
    ) -> None:
        tempo_events = self._tempo_events()
        marker_events = tempo_events or [(0, 0, 0, MetaMessage("set_tempo", tempo=500000, time=0))]
        last_label_x = -1000.0

        self.canvas.create_text(
            left + 6,
            top + 10,
            text="BPM",
            anchor=tk.W,
            fill="#334155",
            font=("Segoe UI", 8),
            tags=("sticky",),
        )

        for event_tick, _, _, msg in marker_events:
            x = self._tick_to_x(event_tick)
            if x < left + PIANO_WIDTH or x > right:
                continue
            bpm = self._format_bpm_value(float(tempo2bpm(msg.tempo)))
            self.canvas.create_line(
                x,
                top,
                x,
                top + 20,
                fill="#0f766e",
                width=2,
                tags=("sticky",),
            )
            self.canvas.create_polygon(
                x,
                top + 8,
                x + 5,
                top + 14,
                x,
                top + 20,
                max(left + PIANO_WIDTH, x - 5),
                top + 14,
                fill="#0f766e",
                outline="",
                tags=("sticky",),
            )
            if x - last_label_x >= 54:
                label_x = min(max(x + 7, left + PIANO_WIDTH + 4), left + width - 44)
                self.canvas.create_text(
                    label_x,
                    top + 10,
                    text=f"{bpm} BPM",
                    anchor=tk.W,
                    fill="#0f766e",
                    font=("Segoe UI", 8),
                    tags=("sticky",),
                )
                last_label_x = x

    def _draw_sticky_program_markers(
        self,
        left: float,
        top: float,
        right: float,
        width: float,
    ) -> None:
        last_label_x = -1000.0

        self.canvas.create_text(
            left + 6,
            top + 28,
            text="音色",
            anchor=tk.W,
            fill="#334155",
            font=("Segoe UI", 8),
            tags=("sticky",),
        )

        for event_tick, _, msg in self._program_events():
            x = self._tick_to_x(event_tick)
            if x < left + PIANO_WIDTH or x > right:
                continue
            label = f"Ch{msg.channel + 1} {GM_PROGRAM_NAMES[msg.program]}"
            self.canvas.create_line(
                x,
                top + 21,
                x,
                top + 38,
                fill="#7c3aed",
                width=2,
                tags=("sticky",),
            )
            self.canvas.create_polygon(
                x,
                top + 24,
                x + 5,
                top + 30,
                x,
                top + 36,
                max(left + PIANO_WIDTH, x - 5),
                top + 30,
                fill="#7c3aed",
                outline="",
                tags=("sticky",),
            )
            if x - last_label_x >= 76:
                label_x = min(max(x + 7, left + PIANO_WIDTH + 4), left + width - 120)
                self.canvas.create_text(
                    label_x,
                    top + 28,
                    text=label,
                    anchor=tk.W,
                    fill="#6d28d9",
                    font=("Segoe UI", 8),
                    tags=("sticky",),
                )
                last_label_x = x

    def _draw_sticky_time_signature_markers(
        self,
        left: float,
        top: float,
        right: float,
        width: float,
    ) -> None:
        last_label_x = -1000.0

        self.canvas.create_text(
            left + 6,
            top + 46,
            text="拍号",
            anchor=tk.W,
            fill="#334155",
            font=("Segoe UI", 8),
            tags=("sticky",),
        )

        for event_tick, numerator, denominator in self._time_signature_events():
            x = self._tick_to_x(event_tick)
            if x < left + PIANO_WIDTH or x > right:
                continue
            label = f"{numerator}/{denominator}"
            self.canvas.create_line(
                x,
                top + 39,
                x,
                top + TEMPO_RULER_HEIGHT,
                fill="#d97706",
                width=2,
                tags=("sticky",),
            )
            self.canvas.create_polygon(
                x,
                top + 42,
                x + 5,
                top + 48,
                x,
                top + 54,
                max(left + PIANO_WIDTH, x - 5),
                top + 48,
                fill="#d97706",
                outline="",
                tags=("sticky",),
            )
            if x - last_label_x >= 54:
                label_x = min(max(x + 7, left + PIANO_WIDTH + 4), left + width - 44)
                self.canvas.create_text(
                    label_x,
                    top + 46,
                    text=label,
                    anchor=tk.W,
                    fill="#b45309",
                    font=("Segoe UI", 8),
                    tags=("sticky",),
                )
                last_label_x = x

    def _draw_sticky_pitch_labels(self, left: float, top: float, bottom: float) -> None:
        for pitch in range(128):
            y = self._pitch_to_y(pitch)
            if y + PITCH_HEIGHT < top + TEMPO_RULER_HEIGHT or y > bottom:
                continue
            self._draw_piano_key(left, pitch, tags=("sticky",))

    def _draw_piano_key(self, left: float, pitch: int, tags: tuple[str, ...]) -> None:
        y = self._pitch_to_y(pitch)
        is_black = pitch % 12 in BLACK_KEY_CLASSES
        is_c = pitch % 12 == 0

        if is_black:
            key_right = left + PIANO_WIDTH * 0.66
            fill = "#111827"
            outline = "#374151"
            text_fill = "#f8fafc"
            text_x = left + 7
            anchor = tk.W
        else:
            key_right = left + PIANO_WIDTH
            fill = "#eef4ff" if is_c else "#ffffff"
            outline = "#cbd5e1" if is_c else "#d1d5db"
            text_fill = "#111827" if is_c else "#374151"
            text_x = left + PIANO_WIDTH - 7
            anchor = tk.E

        self.canvas.create_rectangle(
            left,
            y,
            left + PIANO_WIDTH,
            y + PITCH_HEIGHT,
            fill="#f8fafc",
            outline="",
            tags=tags,
        )
        self.canvas.create_rectangle(
            left,
            y + 1,
            key_right,
            y + PITCH_HEIGHT,
            fill=fill,
            outline=outline,
            tags=tags,
        )
        self.canvas.create_text(
            text_x,
            y + PITCH_HEIGHT / 2,
            text=self._pitch_name(pitch),
            anchor=anchor,
            fill=text_fill,
            font=("Segoe UI", 7, "bold" if is_c else "normal"),
            tags=tags,
        )

    def _pitch_area_bottom(self) -> int:
        return TEMPO_RULER_HEIGHT + 128 * PITCH_HEIGHT

    def _velocity_lane_top(self) -> int:
        return self._pitch_area_bottom() + VELOCITY_LANE_GAP

    def _velocity_lane_bottom(self) -> int:
        return self._velocity_lane_top() + VELOCITY_LANE_HEIGHT

    def _velocity_panel_height(self) -> int:
        return VELOCITY_LANE_PAD_TOP + VELOCITY_LANE_HEIGHT + VELOCITY_LANE_PAD_BOTTOM

    def _canvas_content_height(self) -> int:
        return self._pitch_area_bottom() + self._velocity_panel_height() + 24

    def _sticky_velocity_value_bounds(self) -> tuple[float, float]:
        if not hasattr(self, "canvas"):
            return self._velocity_lane_top(), self._velocity_lane_bottom()

        viewport_top = self.canvas.canvasy(0)
        viewport_bottom = self.canvas.canvasy(max(1, self.canvas.winfo_height()))
        panel_top = viewport_bottom - self._velocity_panel_height()
        min_panel_top = viewport_top + TEMPO_RULER_HEIGHT + 8
        panel_top = max(panel_top, min_panel_top)
        value_top = panel_top + VELOCITY_LANE_PAD_TOP
        return value_top, value_top + VELOCITY_LANE_HEIGHT

    def _sticky_velocity_panel_bounds(self) -> tuple[float, float]:
        value_top, value_bottom = self._sticky_velocity_value_bounds()
        return value_top - VELOCITY_LANE_PAD_TOP, value_bottom + VELOCITY_LANE_PAD_BOTTOM

    def _is_sticky_velocity_y(self, y: float) -> bool:
        if not hasattr(self, "canvas"):
            return False
        panel_top, panel_bottom = self._sticky_velocity_panel_bounds()
        return panel_top <= y <= panel_bottom

    def _event_in_sticky_velocity_lane(self, event: tk.Event) -> bool:
        if not hasattr(self, "canvas"):
            return False
        return self._is_sticky_velocity_y(self.canvas.canvasy(event.y))

    def _piano_key_pitch_at_event(self, event: tk.Event) -> int | None:
        if not self.editor or self.track_index is None:
            return None
        if event.x < 0 or event.x > PIANO_WIDTH:
            return None
        if event.y < TEMPO_RULER_HEIGHT:
            return None

        y = self.canvas.canvasy(event.y)
        if self._is_sticky_velocity_y(y):
            return None
        if y < TEMPO_RULER_HEIGHT or y >= self._pitch_area_bottom():
            return None
        return self._y_to_pitch(y)

    def _lane_value_from_y(self, y: float, minimum: int = 0) -> int:
        drag_state = getattr(self, "drag_state", None)
        use_sticky_bounds = bool(
            drag_state and drag_state.get("kind") in {"velocity", "controller"}
        ) or self._is_sticky_velocity_y(y)
        if use_sticky_bounds:
            top, bottom = self._sticky_velocity_value_bounds()
        else:
            top = self._velocity_lane_top()
            bottom = self._velocity_lane_bottom()
        ratio = (bottom - max(top, min(bottom, y))) / VELOCITY_LANE_HEIGHT
        return max(minimum, min(127, int(round(ratio * (127 - minimum) + minimum))))

    def _velocity_from_y(self, y: float) -> int:
        return self._lane_value_from_y(y, minimum=1)

    def _controller_value_from_y(self, y: float) -> int:
        return self._lane_value_from_y(y, minimum=0)

    def _velocity_bar_coords(
        self,
        note: MidiNote,
        value_top: float | None = None,
        value_bottom: float | None = None,
    ) -> tuple[float, float, float, float]:
        x1 = self._tick_to_x(note.start)
        x2 = max(x1 + MIN_NOTE_WIDTH, self._tick_to_x(note.end))
        if value_top is None or value_bottom is None:
            value_top, value_bottom = self._sticky_velocity_value_bounds()
        bottom = value_bottom
        height = max(2, note.velocity / 127 * VELOCITY_LANE_HEIGHT)
        return x1, bottom - height, x2, bottom

    def _controller_bar_coords(
        self,
        tick: int,
        value: int,
        value_top: float | None = None,
        value_bottom: float | None = None,
    ) -> tuple[float, float, float, float]:
        x = self._tick_to_x(tick)
        if value_top is None or value_bottom is None:
            value_top, value_bottom = self._sticky_velocity_value_bounds()
        bottom = value_bottom
        height = max(2, max(0, min(127, value)) / 127 * VELOCITY_LANE_HEIGHT)
        return x - 3, bottom - height, x + 3, bottom

    def _draw_sticky_velocity_lane(
        self,
        left: float,
        top: float,
        right: float,
        bottom: float,
    ) -> None:
        panel_top, panel_bottom = self._sticky_velocity_panel_bounds()
        value_top, value_bottom = self._sticky_velocity_value_bounds()
        label_right = left + PIANO_WIDTH
        content_left = label_right

        if panel_bottom <= top + TEMPO_RULER_HEIGHT:
            return

        self.canvas.create_rectangle(
            left,
            panel_top,
            right,
            panel_bottom,
            fill="#f8fafc",
            outline="#cbd5e1",
            tags=("sticky", "sticky-velocity"),
        )

        loop_bounds = self._loop_bounds_for_display()
        if loop_bounds is not None:
            loop_start, loop_end = loop_bounds
            loop_x1 = self._tick_to_x(loop_start)
            loop_x2 = self._tick_to_x(loop_end)
            visible_left = max(loop_x1, content_left)
            visible_right = min(loop_x2, right)
            enabled = bool(self.loop_enabled_var.get())
            fill = "#fef3c7" if enabled else "#f1f5f9"
            outline = "#f59e0b" if enabled else "#94a3b8"
            dash = None if enabled else (4, 3)

            if visible_right > visible_left:
                self.canvas.create_rectangle(
                    visible_left,
                    panel_top,
                    visible_right,
                    panel_bottom,
                    fill=fill,
                    outline="",
                    tags=("sticky", "sticky-velocity"),
                )
            for x in (loop_x1, loop_x2):
                if content_left <= x <= right:
                    self.canvas.create_line(
                        x,
                        panel_top,
                        x,
                        panel_bottom,
                        fill=outline,
                        width=2,
                        dash=dash,
                        tags=("sticky", "sticky-velocity"),
                    )

        for value in (32, 64, 96, 127):
            y = value_bottom - value / 127 * VELOCITY_LANE_HEIGHT
            self.canvas.create_line(
                content_left,
                y,
                right,
                y,
                fill="#e2e8f0",
                tags=("sticky", "sticky-velocity"),
            )

        if self._controller_lane_is_velocity():
            visible_start, visible_end = self._visible_tick_range()
            for index in self._visible_note_indexes(visible_start, visible_end):
                note = self.notes[index]
                x1, _, x2, _ = self._velocity_bar_coords(note, value_top, value_bottom)
                if x2 < content_left or x1 > right:
                    continue
                fill, outline = self._velocity_bar_style(index)
                self.canvas.create_rectangle(
                    *self._velocity_bar_coords(note, value_top, value_bottom),
                    fill=fill,
                    outline=outline,
                    tags=("sticky", "sticky-velocity", "velocity", f"velocity-{index}"),
                )
        else:
            for index, (event_tick, _, msg) in enumerate(self._controller_lane_events()):
                x1, _, x2, _ = self._controller_bar_coords(
                    event_tick,
                    msg.value,
                    value_top,
                    value_bottom,
                )
                if x2 < content_left or x1 > right:
                    continue
                self.canvas.create_rectangle(
                    *self._controller_bar_coords(event_tick, msg.value, value_top, value_bottom),
                    fill="#2dd4bf",
                    outline="#0f766e",
                    tags=("sticky", "sticky-velocity", "controller", f"controller-{index}"),
                )
                self.canvas.create_oval(
                    x1 - 1,
                    value_bottom - msg.value / 127 * VELOCITY_LANE_HEIGHT - 3,
                    x2 + 1,
                    value_bottom - msg.value / 127 * VELOCITY_LANE_HEIGHT + 3,
                    fill="#0f766e",
                    outline="",
                    tags=("sticky", "sticky-velocity", "controller", f"controller-{index}"),
                )

        playhead_x = self._tick_to_x(self.playhead_tick)
        if content_left <= playhead_x <= right:
            self.canvas.create_line(
                playhead_x,
                panel_top,
                playhead_x,
                panel_bottom,
                fill="#dc2626",
                width=2,
                tags=("sticky", "sticky-velocity", "sticky-playhead"),
            )

        self.canvas.create_rectangle(
            left,
            panel_top,
            label_right,
            panel_bottom,
            fill="#f3f4f6",
            outline="#cbd5e1",
            tags=("sticky", "sticky-velocity", "sticky-velocity-label"),
        )
        self.canvas.create_text(
            left + 6,
            value_top + 10,
            text=self._controller_lane_label(),
            anchor=tk.W,
            fill="#334155",
            font=("Segoe UI", 8),
            tags=("sticky", "sticky-velocity", "sticky-velocity-label"),
        )

        if not self._controller_lane_is_velocity():
            channel_text = " / ".join(f"Ch{channel + 1}" for channel in self._controller_lane_channels())
            self.canvas.create_text(
                left + 6,
                value_top + 27,
                text=channel_text[:18],
                anchor=tk.W,
                fill="#64748b",
                font=("Segoe UI", 7),
                tags=("sticky", "sticky-velocity", "sticky-velocity-label"),
            )

        for value in (32, 64, 96, 127):
            y = value_bottom - value / 127 * VELOCITY_LANE_HEIGHT
            self.canvas.create_text(
                label_right - 6,
                y,
                text=str(value),
                anchor=tk.E,
                fill="#64748b",
                font=("Segoe UI", 7),
                tags=("sticky", "sticky-velocity", "sticky-velocity-label"),
            )

    def _note_canvas_coords(self, note: MidiNote) -> tuple[float, float, float, float]:
        x1 = self._tick_to_x(note.start)
        x2 = max(x1 + MIN_NOTE_WIDTH, self._tick_to_x(note.end))
        y1 = self._pitch_to_y(note.note) + 1
        y2 = y1 + PITCH_HEIGHT - 2
        return x1, y1, x2, y2

    def _note_canvas_style(self, index: int) -> tuple[str, str]:
        note = self.notes[index] if 0 <= index < len(self.notes) else None
        if note is not None and note.muted:
            if index in self.selected_note_indexes:
                return "#94a3b8", "#475569"
            return "#64748b", "#334155"
        if index in self.selected_note_indexes:
            if index == self.selected_note_index:
                return "#f59e0b", "#92400e"
            return "#fbbf24", "#b45309"
        track_index = self.track_index if self.track_index is not None else 0
        return self._track_color(track_index), self._track_color_outline(track_index)

    def _velocity_bar_style(self, index: int) -> tuple[str, str]:
        if index in self.selected_note_indexes:
            if index == self.selected_note_index:
                return "#f97316", "#9a3412"
            return "#fbbf24", "#b45309"
        return "#60a5fa", "#2563eb"

    def _update_note_canvas_item(self, index: int) -> bool:
        if not 0 <= index < len(self.notes):
            return False

        self._invalidate_note_view_index()
        items = self.canvas.find_withtag(f"note-{index}")
        if not items:
            return False

        note = self.notes[index]
        self.canvas.coords(items[0], *self._note_canvas_coords(note))
        fill, outline = self._note_canvas_style(index)
        self.canvas.itemconfigure(items[0], fill=fill, outline=outline)
        self._update_velocity_canvas_item(index)
        self._ensure_scrollregion_for_tick(note.end)
        self._raise_canvas_layers()
        return True

    def _update_velocity_canvas_item(self, index: int) -> bool:
        if not 0 <= index < len(self.notes):
            return False

        items = self.canvas.find_withtag(f"velocity-{index}")
        if not items:
            return False

        note = self.notes[index]
        self.canvas.coords(items[0], *self._velocity_bar_coords(note))
        fill, outline = self._velocity_bar_style(index)
        self.canvas.itemconfigure(items[0], fill=fill, outline=outline)
        self._raise_canvas_layers()
        return True

    def _update_controller_canvas_item(self, index: int) -> bool:
        events = self._controller_lane_events()
        if not 0 <= index < len(events):
            return False

        items = self.canvas.find_withtag(f"controller-{index}")
        if not items:
            return False

        tick, _, msg = events[index]
        coords = self._controller_bar_coords(tick, msg.value)
        top_y = coords[1]
        for item in items:
            item_type = self.canvas.type(item)
            if item_type == "rectangle":
                self.canvas.coords(item, *coords)
            elif item_type == "oval":
                x1, _, x2, _ = coords
                self.canvas.coords(item, x1 - 1, top_y - 3, x2 + 1, top_y + 3)
        self._raise_canvas_layers()
        return True

    def _ensure_scrollregion_for_tick(self, tick: int) -> None:
        try:
            x1, y1, x2, y2 = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            return

        needed_width = self._tick_to_x(tick) + 240
        if needed_width > x2:
            self.canvas.configure(scrollregion=(x1, y1, needed_width, y2))
            self._overview_total_ticks = max(self._overview_total_ticks, int(tick))
            self._redraw_overview()

    def _pitch_name(self, pitch: int) -> str:
        return f"{PITCH_NAMES[pitch % 12]}{pitch // 12 - 1}"

    def _tick_to_x(self, tick: int) -> float:
        return PIANO_WIDTH + tick * self.pixels_per_tick

    def _x_to_tick(self, x: float) -> int:
        return max(0, int(round((x - PIANO_WIDTH) / self.pixels_per_tick)))

    def _pitch_to_y(self, pitch: int) -> float:
        return TEMPO_RULER_HEIGHT + (127 - pitch) * PITCH_HEIGHT

    def _y_to_pitch(self, y: float) -> int:
        return max(0, min(127, 127 - int((y - TEMPO_RULER_HEIGHT) // PITCH_HEIGHT)))

    def _note_index_from_item(self, item: int) -> int | None:
        for tag in self.canvas.gettags(item):
            if tag.startswith("note-"):
                return int(tag.split("-", 1)[1])
        return None

    def _velocity_index_from_item(self, item: int) -> int | None:
        for tag in self.canvas.gettags(item):
            if tag.startswith("velocity-"):
                return int(tag.split("-", 1)[1])
        return None

    def _controller_index_from_item(self, item: int) -> int | None:
        for tag in self.canvas.gettags(item):
            if tag.startswith("controller-"):
                return int(tag.split("-", 1)[1])
        return None

    def _note_drag_mode_for_item(self, item: int, x: float) -> str:
        coords = self.canvas.coords(item)
        if len(coords) < 4:
            return "move"

        x1, _, x2, _ = coords[:4]
        width = max(1.0, x2 - x1)
        if width <= NOTE_RESIZE_HANDLE_WIDTH * 2:
            midpoint = x1 + width / 2
            return "resize-right" if x >= midpoint else "resize-left"

        if x >= x2 - NOTE_RESIZE_HANDLE_WIDTH:
            return "resize-right"
        if x <= x1 + NOTE_RESIZE_HANDLE_WIDTH:
            return "resize-left"
        return "move"

    def _note_hit_at_event(self, event: tk.Event) -> tuple[int, str] | None:
        items = self.canvas.find_withtag("current")
        if not items:
            return None
        index = self._note_index_from_item(items[0])
        if index is None:
            return None
        mode = self._note_drag_mode_for_item(items[0], self.canvas.canvasx(event.x))
        return index, mode

    def _note_index_at_event(self, event: tk.Event) -> int | None:
        hit = self._note_hit_at_event(event)
        if hit is None:
            return None
        return hit[0]

    def _velocity_index_at_event(self, event: tk.Event) -> int | None:
        if not self._controller_lane_is_velocity():
            return None
        items = self.canvas.find_withtag("current")
        if not items:
            return None
        index = self._velocity_index_from_item(items[0])
        if index is None or not 0 <= index < len(self.notes):
            return None
        return index

    def _controller_index_at_event(self, event: tk.Event) -> int | None:
        if self._controller_lane_is_velocity():
            return None
        items = self.canvas.find_withtag("current")
        if not items:
            return None
        index = self._controller_index_from_item(items[0])
        if index is None or not 0 <= index < len(self._controller_lane_events()):
            return None
        return index

    def _note_indexes_in_box(self, x1: float, y1: float, x2: float, y2: float) -> list[int]:
        left, right = sorted((x1, x2))
        top, bottom = sorted((y1, y2))
        indexes = []
        start_tick = self._x_to_tick(left)
        end_tick = self._x_to_tick(right)
        for index in self._visible_note_indexes(start_tick, end_tick):
            note = self.notes[index]
            note_x1, note_y1, note_x2, note_y2 = self._note_canvas_coords(note)
            if note_x2 >= left and note_x1 <= right and note_y2 >= top and note_y1 <= bottom:
                indexes.append(index)
        return indexes

    def _dragged_notes_changed(self, drag_state: dict) -> bool:
        for index, (start, end, note) in drag_state.get("notes", {}).items():
            if not 0 <= index < len(self.notes):
                continue
            current = self.notes[index]
            if current.start != start or current.end != end or current.note != note:
                return True
        return False

    def _velocity_drag_changed(self, drag_state: dict) -> bool:
        for index, velocity in drag_state.get("velocities", {}).items():
            if 0 <= index < len(self.notes) and self.notes[index].velocity != velocity:
                return True
        return False

    def _controller_drag_changed(self, drag_state: dict) -> bool:
        if drag_state.get("created"):
            return True
        msg = drag_state.get("message")
        if msg is None:
            return False
        return getattr(msg, "value", None) != drag_state.get("original_value")

    def _controller_message_at_tick(
        self,
        track_index: int,
        tick: int,
        channel: int,
        control: int,
    ) -> Message | None:
        if not self.editor:
            return None

        absolute_tick = 0
        for msg in self.editor.midi.tracks[track_index]:
            absolute_tick += msg.time
            if (
                absolute_tick == tick
                and msg.type == "control_change"
                and msg.channel == channel
                and msg.control == control
            ):
                return msg
        return None

    def _controller_event_index_for_message(self, target: Message) -> int | None:
        for index, (_, _, msg) in enumerate(self._controller_lane_events()):
            if msg is target:
                return index
        return None

    def _controller_status_text(self, msg: Message, tick: int) -> str:
        return (
            f"{self._controller_lane_label()}：Ch{msg.channel + 1} "
            f"{msg.value} @ {self._format_tick_position(tick)}"
        )

    def _begin_controller_lane_edit(
        self,
        event: tk.Event,
        event_index: int | None,
    ) -> bool:
        if not self.editor or self.track_index is None:
            return False

        control = self._controller_lane_control()
        if control is None:
            return False

        self.stop_playback(update_status=False)
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        value = self._controller_value_from_y(canvas_y)
        snapshot = self._capture_undo_snapshot(f"调整{self._controller_lane_label()}")
        created = False
        original_value: int | None
        tick: int
        msg: Message | None

        if event_index is not None:
            events = self._controller_lane_events()
            if not 0 <= event_index < len(events):
                return False
            tick, _, msg = events[event_index]
            original_value = int(msg.value)
            if msg.value != value:
                msg.value = value
        else:
            tick = self._snap_tick(self._x_to_tick(canvas_x))
            channel = self._controller_lane_insert_channel()
            existing = self._controller_message_at_tick(self.track_index, tick, channel, control)
            original_value = int(existing.value) if existing is not None else None
            msg, _, created = self._set_controller_at_tick(
                self.track_index,
                tick,
                channel,
                control,
                value,
            )
            if msg is None:
                return False
            event_index = self._controller_event_index_for_message(msg)

        if event_index is None:
            self._draw_piano_roll()
            event_index = self._controller_event_index_for_message(msg)
        else:
            if not self._update_controller_canvas_item(event_index):
                self._draw_piano_roll()

        self.drag_state = {
            "kind": "controller",
            "index": event_index,
            "tick": tick,
            "message": msg,
            "original_value": original_value,
            "created": created,
            "undo_snapshot": snapshot,
        }
        self._set_status_and_log(self._controller_status_text(msg, tick))
        return True

    def _on_canvas_motion(self, event: tk.Event) -> None:
        if self.drag_state:
            if self.drag_state.get("kind") == "selection":
                self.canvas.configure(cursor="crosshair")
                return
            if self.drag_state.get("kind") == "velocity":
                self.canvas.configure(cursor="sb_v_double_arrow")
                return
            if self.drag_state.get("kind") == "controller":
                self.canvas.configure(cursor="sb_v_double_arrow")
                return
            mode = self.drag_state.get("mode")
        else:
            if self._piano_key_pitch_at_event(event) is not None:
                self.canvas.configure(cursor="hand2")
                return
            if self._velocity_index_at_event(event) is not None:
                self.canvas.configure(cursor="sb_v_double_arrow")
                return
            if self._controller_index_at_event(event) is not None:
                self.canvas.configure(cursor="sb_v_double_arrow")
                return
            if (
                not self._controller_lane_is_velocity()
                and self._event_in_sticky_velocity_lane(event)
            ):
                self.canvas.configure(cursor="crosshair")
                return
            hit = self._note_hit_at_event(event)
            mode = hit[1] if hit else None

        if mode in ("resize-left", "resize-right"):
            self.canvas.configure(cursor="sb_h_double_arrow")
        else:
            self.canvas.configure(cursor="")

    def _on_canvas_press(self, event: tk.Event) -> None:
        self.canvas.focus_set()
        canvas_x = self.canvas.canvasx(event.x)
        canvas_y = self.canvas.canvasy(event.y)
        piano_key_pitch = self._piano_key_pitch_at_event(event)
        if piano_key_pitch is not None:
            self.drag_state = None
            self._preview_piano_key(piano_key_pitch)
            return

        if (
            not self._controller_lane_is_velocity()
            and self._event_in_sticky_velocity_lane(event)
        ):
            controller_index = self._controller_index_at_event(event)
            if self._begin_controller_lane_edit(event, controller_index):
                return
            self.drag_state = None
            return

        velocity_index = self._velocity_index_at_event(event)
        if velocity_index is not None:
            if self._event_has_ctrl(event):
                selection = self._valid_selected_note_indexes()
                if velocity_index in selection:
                    selection.remove(velocity_index)
                else:
                    selection.add(velocity_index)
                self._set_note_selection(
                    selection,
                    velocity_index if velocity_index in selection else None,
                )
                self.drag_state = None
                self._draw_piano_roll()
                self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")
                return

            if self._event_has_shift(event):
                selection = self._valid_selected_note_indexes()
                selection.add(velocity_index)
                self._set_note_selection(selection, velocity_index)
                self.drag_state = None
                self._draw_piano_roll()
                self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")
                return

            if velocity_index not in self.selected_note_indexes:
                self._set_note_selection([velocity_index], velocity_index)
            else:
                self._set_note_selection(self._valid_selected_note_indexes(), velocity_index)

            edited_indexes = sorted(self._valid_selected_note_indexes()) or [velocity_index]
            self.drag_state = {
                "kind": "velocity",
                "index": velocity_index,
                "y": canvas_y,
                "velocities": {
                    index: self.notes[index].velocity
                    for index in edited_indexes
                    if 0 <= index < len(self.notes)
                },
                "undo_snapshot": self._capture_undo_snapshot("调整力度"),
            }
            self._draw_piano_roll()
            return

        if self._event_in_sticky_velocity_lane(event):
            self.drag_state = None
            return

        hit = self._note_hit_at_event(event)
        if hit is None:
            self.drag_state = {
                "kind": "selection",
                "x": canvas_x,
                "y": canvas_y,
                "box_id": None,
                "moved": False,
                "additive": self._event_has_ctrl(event) or self._event_has_shift(event),
                "initial_selection": tuple(sorted(self._valid_selected_note_indexes())),
            }
            return

        index, mode = hit
        self._preview_existing_note(index)
        if self._event_has_ctrl(event):
            selected = self._valid_selected_note_indexes()
            if index in selected:
                # Ctrl + 拖拽选中音符 → 复制拖拽
                sel_indexes = sorted(selected)
                orig_notes = {
                    item: (self.notes[item].start, self.notes[item].end, self.notes[item].note)
                    for item in sel_indexes
                }
                self.drag_state = {
                    "kind": "copy-drag",
                    "index": index,
                    "mode": "move",
                    "x": canvas_x,
                    "y": canvas_y,
                    "notes": orig_notes,
                    "activated": False,
                }
                self._draw_piano_roll()
                return
            # Ctrl + 点击未选中音符 → 切换选中
            selection = self._valid_selected_note_indexes()
            if index in selection:
                selection.remove(index)
            else:
                selection.add(index)
            self._set_note_selection(selection, index if index in selection else None)
            self.drag_state = None
            self._draw_piano_roll()
            self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")
            return

        if self._event_has_shift(event):
            selection = self._valid_selected_note_indexes()
            selection.add(index)
            self._set_note_selection(selection, index)
            self.drag_state = None
            self._draw_piano_roll()
            self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")
            return

        if index not in self.selected_note_indexes:
            self._set_note_selection([index], index)
        else:
            self._set_note_selection(self._valid_selected_note_indexes(), index)

        selected_indexes = sorted(self._valid_selected_note_indexes())
        edited_indexes = selected_indexes
        original_notes = {
            item: (self.notes[item].start, self.notes[item].end, self.notes[item].note)
            for item in edited_indexes
            if 0 <= item < len(self.notes)
        }
        self.drag_state = {
            "kind": "notes",
            "index": index,
            "mode": mode,
            "x": canvas_x,
            "y": canvas_y,
            "notes": original_notes,
            "undo_snapshot": self._capture_undo_snapshot("调整音符"),
        }
        self._draw_piano_roll()

    def _on_canvas_drag(self, event: tk.Event) -> None:
        if not self.drag_state:
            return

        if self.drag_state.get("kind") == "selection":
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)
            moved = abs(x - self.drag_state["x"]) >= 3 or abs(y - self.drag_state["y"]) >= 3
            self.drag_state["moved"] = self.drag_state["moved"] or moved
            if not self.drag_state["moved"]:
                return

            box_id = self.drag_state.get("box_id")
            if box_id is None:
                box_id = self.canvas.create_rectangle(
                    self.drag_state["x"],
                    self.drag_state["y"],
                    x,
                    y,
                    outline="#f59e0b",
                    dash=(4, 2),
                    width=1,
                    tags=("selection-box",),
                )
                self.drag_state["box_id"] = box_id
            else:
                self.canvas.coords(box_id, self.drag_state["x"], self.drag_state["y"], x, y)
            self.canvas.tag_raise("selection-box")

            # ★ 框选过程中，鼠标移到框内音符上则自动转为拖拽
            hit = self._note_hit_at_event(event)
            if hit is not None:
                index, mode = hit
                bx1, by1 = self.drag_state["x"], self.drag_state["y"]
                bx2, by2 = x, y
                x1, y1 = min(bx1, bx2), min(by1, by2)
                x2, y2 = max(bx1, bx2), max(by1, by2)
                notes_in_box = set(self._note_indexes_in_box(x1, y1, x2, y2))
                if index in notes_in_box:
                    self.canvas.delete(box_id)
                    self._set_note_selection(sorted(notes_in_box))
                    selected = sorted(notes_in_box)
                    original_notes = {
                        item: (self.notes[item].start, self.notes[item].end, self.notes[item].note)
                        for item in selected
                        if 0 <= item < len(self.notes)
                    }
                    self.drag_state = {
                        "kind": "notes",
                        "index": index,
                        "mode": mode,
                        "x": self.canvas.canvasx(event.x),
                        "y": self.canvas.canvasy(event.y),
                        "notes": original_notes,
                        "undo_snapshot": self._capture_undo_snapshot("调整音符"),
                    }
                    self._draw_piano_roll()
                    return
            return

        if self.drag_state.get("kind") == "velocity":
            y = self.canvas.canvasy(event.y)
            original_velocities = self.drag_state.get("velocities", {})
            amount = len(original_velocities)

            if amount <= 1:
                # 单个音符：等量加减
                delta = self._velocity_from_y(y) - self._velocity_from_y(self.drag_state["y"])
                for note_index, velocity in original_velocities.items():
                    if 0 <= note_index < len(self.notes):
                        self.notes[note_index].velocity = max(1, min(127, velocity + delta))
            else:
                # 多音符：等比缩放（保持相对比例）
                drag_index = self.drag_state["index"]
                note_drag_orig = original_velocities.get(drag_index, 0)
                if note_drag_orig > 0:
                    drag_y_delta = self._velocity_from_y(y) - self._velocity_from_y(self.drag_state["y"])
                    drag_new = max(1, min(127, note_drag_orig + drag_y_delta))
                    ratio = drag_new / note_drag_orig
                    for note_index, orig_v in original_velocities.items():
                        if 0 <= note_index < len(self.notes):
                            if note_index == drag_index:
                                self.notes[note_index].velocity = drag_new
                            else:
                                self.notes[note_index].velocity = max(1, min(127, round(orig_v * ratio)))
                else:
                    # 回退到等量加减
                    delta = self._velocity_from_y(y) - self._velocity_from_y(self.drag_state["y"])
                    for note_index, velocity in original_velocities.items():
                        if 0 <= note_index < len(self.notes):
                            self.notes[note_index].velocity = max(1, min(127, velocity + delta))

            changed = self._velocity_drag_changed(self.drag_state)
            self.dirty = self.dirty or changed
            self.track_dirty = self.track_dirty or changed
            updated = True
            for note_index in original_velocities:
                updated = self._update_velocity_canvas_item(note_index) and updated
            if not updated:
                self._redraw_note_layer()
            if changed:
                self._set_status_and_log(
                    f"力度：{self.notes[self.drag_state['index']].velocity}"
                )
            return

        if self.drag_state.get("kind") == "controller":
            msg = self.drag_state.get("message")
            if msg is None:
                return
            y = self.canvas.canvasy(event.y)
            msg.value = self._controller_value_from_y(y)
            event_index = self.drag_state.get("index")
            if not isinstance(event_index, int) or not self._update_controller_canvas_item(event_index):
                self._draw_piano_roll()
            self._set_status_and_log(self._controller_status_text(msg, self.drag_state["tick"]))
            return

        if self.drag_state.get("kind") == "copy-drag":
            x = self.canvas.canvasx(event.x)
            y = self.canvas.canvasy(event.y)
            moved = abs(x - self.drag_state["x"]) >= 3 or abs(y - self.drag_state["y"]) >= 3
            if not moved:
                return
            if not self.drag_state.get("activated"):
                # 首次移动：创建拷贝，切换到普通拖拽
                self.drag_state["activated"] = True
                undo_snapshot = self._capture_undo_snapshot("复制拖拽音符")
                original_notes = self.drag_state["notes"]
                copy_indexes = []
                for item in sorted(original_notes.keys()):
                    orig = self.notes[item]
                    self.notes.append(
                        MidiNote(
                            start=orig.start,
                            end=orig.end,
                            note=orig.note,
                            velocity=orig.velocity,
                            channel=orig.channel,
                        )
                    )
                    copy_indexes.append(len(self.notes) - 1)
                self._set_note_selection(copy_indexes, copy_indexes[0])
                new_original = {
                    idx: (self.notes[idx].start, self.notes[idx].end, self.notes[idx].note)
                    for idx in copy_indexes
                }
                self.drag_state = {
                    "kind": "notes",
                    "index": copy_indexes[0],
                    "mode": "move",
                    "x": self.drag_state["x"],
                    "y": self.drag_state["y"],
                    "notes": new_original,
                    "undo_snapshot": undo_snapshot,
                }
                self._draw_piano_roll()
            return

        index = self.drag_state["index"]
        if index >= len(self.notes):
            return

        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        dx_ticks = int(round((x - self.drag_state["x"]) / self.pixels_per_tick))
        dy_notes = int(round((self.drag_state["y"] - y) / PITCH_HEIGHT))

        mode = self.drag_state.get("mode", "move")
        snap_step = self._snap_ticks()
        original_notes = self.drag_state.get("notes", {})
        if mode == "resize-right":
            for note_index, (start, end, _) in original_notes.items():
                if not 0 <= note_index < len(self.notes):
                    continue
                new_end = self._snap_tick(end + dx_ticks)
                self.notes[note_index].start = start
                self.notes[note_index].end = max(
                    self._next_snap_after(self.notes[note_index].start, snap_step),
                    new_end,
                )
        elif mode == "resize-left":
            for note_index, (start, end, _) in original_notes.items():
                if not 0 <= note_index < len(self.notes):
                    continue
                new_start = self._snap_tick(start + dx_ticks)
                self.notes[note_index].end = end
                self.notes[note_index].start = max(
                    0,
                    min(self._previous_snap_before(end, snap_step), new_start),
                )
        else:
            if not original_notes:
                return
            primary_start = original_notes.get(index, next(iter(original_notes.values())))[0]
            target_start = max(0, self._snap_tick(primary_start + dx_ticks))
            effective_dx = target_start - primary_start
            min_start = min(start + effective_dx for start, _, _ in original_notes.values())
            if min_start < 0:
                effective_dx -= min_start

            for note_index, (start, end, note) in original_notes.items():
                if not 0 <= note_index < len(self.notes):
                    continue
                duration = end - start
                new_start = max(0, start + effective_dx)
                self.notes[note_index].start = new_start
                self.notes[note_index].end = new_start + max(1, duration)
                self.notes[note_index].note = max(0, min(127, note + dy_notes))

        changed = self._dragged_notes_changed(self.drag_state)
        self.dirty = self.dirty or changed
        self.track_dirty = self.track_dirty or changed
        updated = True
        for note_index in original_notes:
            updated = self._update_note_canvas_item(note_index) and updated
        if not updated:
            self._redraw_note_layer()

    def _on_canvas_release(self, event: tk.Event) -> None:
        if not self.drag_state:
            return

        if self.drag_state.get("kind") == "copy-drag":
            # 未实际拖拽（Ctrl+单击），不做任何修改
            self.drag_state = None
            return

        if self.drag_state.get("kind") == "selection":
            drag_state = self.drag_state
            self.drag_state = None
            if drag_state.get("box_id") is not None:
                self.canvas.delete(drag_state["box_id"])

            if drag_state.get("moved"):
                x = self.canvas.canvasx(event.x)
                y = self.canvas.canvasy(event.y)
                selection = set(
                    self._note_indexes_in_box(drag_state["x"], drag_state["y"], x, y)
                )
                if drag_state.get("additive"):
                    selection.update(drag_state.get("initial_selection", ()))
                self._set_note_selection(selection)
                self._draw_piano_roll()
                self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")
            else:
                if not drag_state.get("additive"):
                    self._set_note_selection(set())
                tick = self._snap_tick(self._x_to_tick(self.canvas.canvasx(event.x)))
                self.set_playback_start(tick)
            self.canvas.focus_set()
            return

        if self.drag_state.get("kind") == "velocity":
            changed = self._velocity_drag_changed(self.drag_state)
            edited_count = len(self.drag_state.get("velocities", {}))
            undo_snapshot = self.drag_state.get("undo_snapshot")
            self.drag_state = None
            if changed:
                self._append_undo_snapshot(undo_snapshot)
                self._commit_notes_to_editor(mark_dirty=True)
                self._draw_piano_roll()
                self._refresh_messages()
                self._refresh_tracks(keep_selection=True)
                self._set_status_and_log(f"已调整 {edited_count} 个音符力度")
            else:
                self.track_dirty = False
                if isinstance(undo_snapshot, dict):
                    self.dirty = bool(undo_snapshot.get("dirty", self.dirty))
                self._draw_piano_roll()
            self.canvas.focus_set()
            return

        if self.drag_state.get("kind") == "controller":
            changed = self._controller_drag_changed(self.drag_state)
            undo_snapshot = self.drag_state.get("undo_snapshot")
            msg = self.drag_state.get("message")
            tick = int(self.drag_state.get("tick", 0))
            self.drag_state = None
            if changed:
                self._append_undo_snapshot(undo_snapshot)
                self.dirty = True
                self._invalidate_meta_cache()
                self._draw_piano_roll()
                self._refresh_messages()
                self._refresh_tracks(keep_selection=True)
                if msg is not None:
                    self._set_status_and_log(f"已写入{self._controller_status_text(msg, tick)}")
            else:
                if isinstance(undo_snapshot, dict):
                    self.dirty = bool(undo_snapshot.get("dirty", self.dirty))
                self._draw_piano_roll()
            self.canvas.focus_set()
            return

        changed = self._dragged_notes_changed(self.drag_state)
        edited_count = len(self.drag_state.get("notes", {}))
        undo_snapshot = self.drag_state.get("undo_snapshot")
        self.drag_state = None
        if changed:
            self._append_undo_snapshot(undo_snapshot)
            self._commit_notes_to_editor(mark_dirty=True)
            self._draw_piano_roll()
            self._refresh_messages()
            self._refresh_tracks(keep_selection=True)
            if edited_count > 1:
                self._set_status_and_log(f"已调整 {edited_count} 个音符")
        else:
            self.track_dirty = False
            if isinstance(undo_snapshot, dict):
                self.dirty = bool(undo_snapshot.get("dirty", self.dirty))
            self._draw_piano_roll()
        self.canvas.focus_set()

    def _on_canvas_double_click(self, event: tk.Event) -> None:
        self.canvas.focus_set()
        if not self.editor or self.track_index is None:
            return
        if self._piano_key_pitch_at_event(event) is not None:
            return
        if self._event_in_sticky_velocity_lane(event):
            return
        canvas_y = self.canvas.canvasy(event.y)
        if canvas_y < TEMPO_RULER_HEIGHT or canvas_y >= self._pitch_area_bottom():
            return
        if self._note_index_at_event(event) is not None:
            return

        tick = self._snap_tick(self._x_to_tick(self.canvas.canvasx(event.x)))
        pitch = self._y_to_pitch(canvas_y)
        duration = self._duration_ticks()
        velocity = max(1, min(127, int(self.velocity_var.get() or 80)))
        self._push_undo_snapshot("新增音符")
        self.notes.append(MidiNote(start=tick, end=tick + duration, note=pitch, velocity=velocity))
        self._set_note_selection([len(self.notes) - 1], len(self.notes) - 1)
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)

    def _on_canvas_right_click(self, event: tk.Event) -> None:
        self.canvas.focus_set()
        if self._piano_key_pitch_at_event(event) is not None:
            return

        index = None
        if self._event_in_sticky_velocity_lane(event):
            index = self._velocity_index_at_event(event)
            if index is None:
                return
        else:
            index = self._note_index_at_event(event)

        if index is not None:
            if index not in self.selected_note_indexes:
                self._set_note_selection([index], index)
                self._draw_piano_roll()
            else:
                self._set_note_selection(self._valid_selected_note_indexes(), index)
            self._show_note_context_menu(event, index)
            return

        canvas_y = self.canvas.canvasy(event.y)
        if TEMPO_RULER_HEIGHT <= canvas_y < self._pitch_area_bottom():
            tick = self._snap_tick(self._x_to_tick(self.canvas.canvasx(event.x)))
            self._show_piano_roll_context_menu(event, tick)

    def _show_note_context_menu(self, event: tk.Event, index: int) -> None:
        if not 0 <= index < len(self.notes):
            return

        selected_count = len(self._valid_selected_note_indexes())
        label_suffix = f"（{selected_count} 个）" if selected_count > 1 else ""
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(label="试听", command=lambda: self._preview_existing_note(index))
        menu.add_separator()
        menu.add_command(label=f"复制{label_suffix}", command=self.copy_selected_notes)
        menu.add_command(label=f"删除{label_suffix}", command=self.delete_selected_note)
        menu.add_separator()
        menu.add_command(label=f"分割{label_suffix}", command=self._split_notes_at_playhead)
        # 判断选中音符中是否全是静音/全没静音，决定菜单文字
        selected = self._valid_selected_note_indexes()
        any_muted = any(self.notes[i].muted for i in selected)
        all_muted = all(self.notes[i].muted for i in selected) if selected else False
        if all_muted:
            mute_label = f"取消静音{label_suffix}"
        elif any_muted:
            mute_label = f"切换静音{label_suffix}"
        else:
            mute_label = f"静音{label_suffix}"
        menu.add_command(label=mute_label, command=self.toggle_selected_notes_mute)
        menu.add_separator()
        menu.add_command(label="移动到播放头", command=self.move_selected_notes_to_playhead)
        menu.add_command(label="按当前吸附量化", command=self.quantize_selected_notes)
        menu.add_command(label="设为当前时值", command=self.set_selected_notes_to_current_duration)
        menu.add_command(label="缩短一步", command=self.shrink_selected_notes)
        menu.add_command(label="拉长一步", command=self.lengthen_selected_notes)
        menu.add_command(label="力度设为当前值", command=self.set_selected_notes_to_current_velocity)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _show_piano_roll_context_menu(self, event: tk.Event, tick: int) -> None:
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(label="从这里播放", command=lambda: self.set_playback_start(tick))
        paste_state = tk.NORMAL if self.clipboard_notes else tk.DISABLED
        menu.add_command(
            label="粘贴到这里",
            state=paste_state,
            command=lambda: self._paste_notes_at_tick(tick),
        )
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def select_all_notes(self) -> None:
        if not self.notes:
            return
        self._set_note_selection(set(range(len(self.notes))))
        self._draw_piano_roll()
        self._set_status_and_log(f"已选中 {len(self.selected_note_indexes)} 个音符")

    def copy_selected_notes(self) -> None:
        indexes = sorted(self._valid_selected_note_indexes())
        if not indexes:
            self._set_status_and_log("请先选中要复制的音符")
            return

        anchor_tick = min(self.notes[index].start for index in indexes)
        self.clipboard_notes = [
            MidiNote(
                start=self.notes[index].start - anchor_tick,
                end=self.notes[index].end - anchor_tick,
                note=self.notes[index].note,
                velocity=self.notes[index].velocity,
                channel=self.notes[index].channel,
            )
            for index in indexes
        ]
        self._set_status_and_log(f"已复制 {len(self.clipboard_notes)} 个音符")

    def cut_selected_notes(self) -> None:
        self.copy_selected_notes()
        self.delete_selected_note()

    def paste_notes(self) -> None:
        self._paste_notes_at_tick(self.playhead_tick)

    def _paste_notes_at_tick(self, tick: int) -> None:
        if not self.editor or self.track_index is None:
            self._set_status_and_log("请先选择一个轨道再粘贴")
            return
        if not self.clipboard_notes:
            self._set_status_and_log("剪贴板里没有音符")
            return

        insert_tick = self._snap_tick(tick)
        self._push_undo_snapshot("粘贴音符")
        new_indexes = []
        for item in self.clipboard_notes:
            self.notes.append(
                MidiNote(
                    start=insert_tick + item.start,
                    end=insert_tick + item.end,
                    note=item.note,
                    velocity=item.velocity,
                    channel=item.channel,
                )
            )
            new_indexes.append(len(self.notes) - 1)

        self._set_note_selection(new_indexes, new_indexes[-1] if new_indexes else None)
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._set_status_and_log(
            f"已在 {self._format_tick_position(insert_tick)} 粘贴 {len(new_indexes)} 个音符"
        )

    def _on_mousewheel(self, event: tk.Event) -> str:
        direction = -1 if event.delta > 0 else 1
        if event.state & 0x0004:
            if event.delta > 0:
                self.zoom_in(center_x=self.canvas.canvasx(event.x))
            else:
                self.zoom_out(center_x=self.canvas.canvasx(event.x))
        elif event.state & 0x0001:
            self.canvas.xview_scroll(direction, "units")
            self._redraw_visible_layers()
        else:
            self.canvas.yview_scroll(direction, "units")
            self._redraw_visible_layers()
        return "break"

    def delete_selected_note(self) -> None:
        indexes = sorted(self._valid_selected_note_indexes(), reverse=True)
        if not indexes:
            return

        self._push_undo_snapshot("删除音符")
        for index in indexes:
            self.notes.pop(index)
        self._set_note_selection(set())
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._set_status_and_log(f"已删除 {len(indexes)} 个音符")

    def _split_notes_at_playhead(self) -> None:
        """在播放头位置分割选中的音符。"""
        indexes = sorted(self._valid_selected_note_indexes(), reverse=True)
        if not indexes:
            self._set_status_and_log("请先选中要分割的音符")
            return

        split_tick = self.playhead_tick
        new_notes: list[MidiNote] = []
        split_count = 0

        # 逆序遍历，一边 split 一边替换
        for idx in reversed(indexes):
            note = self.notes[idx]
            if note.start < split_tick < note.end:
                # 左半
                left = MidiNote(
                    start=note.start, end=split_tick,
                    note=note.note, velocity=note.velocity,
                )
                # 右半
                right = MidiNote(
                    start=split_tick, end=note.end,
                    note=note.note, velocity=note.velocity,
                )
                self.notes[idx] = left
                new_notes.append(right)
                split_count += 1

        if split_count == 0:
            self._set_status_and_log("选中音符未跨越播放头，无需分割")
            return

        self._push_undo_snapshot("分割音符")

        # 追加右半音符
        for n in new_notes:
            self.notes.append(n)

        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._set_status_and_log(f"已分割 {split_count} 个音符")

    def _selected_note_indexes_for_edit(self) -> list[int]:
        indexes = sorted(self._valid_selected_note_indexes())
        if not indexes:
            self._set_status_and_log("请先选中要编辑的音符")
        return indexes

    def _finish_selected_note_edit(
        self,
        snapshot: dict[str, object] | None,
        changed: bool,
        status: str,
    ) -> None:
        if not changed:
            self._set_status_and_log("音符没有变化")
            return

        self._append_undo_snapshot(snapshot)
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._refresh_tracks(keep_selection=True)
        self._set_status_and_log(status)

    def quantize_selected_notes(self) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = self._selected_note_indexes_for_edit()
        if not indexes:
            return

        step = self._snap_ticks()
        if step is None:
            self._set_status_and_log("当前吸附模式为关闭，不能量化")
            return
        snapshot = self._capture_undo_snapshot("量化选中音符")
        changed = False
        for index in indexes:
            note = self.notes[index]
            start = self._snap_tick(note.start)
            end = self._snap_tick(note.end)
            if end <= start:
                end = start + step
            if note.start != start or note.end != end:
                note.start = start
                note.end = end
                changed = True

        self._finish_selected_note_edit(
            snapshot,
            changed,
            f"已量化 {len(indexes)} 个音符到 {self.quantize_choice_var.get()}",
        )

    def set_selected_notes_to_current_duration(self) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = self._selected_note_indexes_for_edit()
        if not indexes:
            return

        duration = self._duration_ticks()
        snapshot = self._capture_undo_snapshot("设置选中音符时值")
        changed = False
        for index in indexes:
            note = self.notes[index]
            end = note.start + duration
            if note.end != end:
                note.end = end
                changed = True

        self._finish_selected_note_edit(
            snapshot,
            changed,
            f"已把 {len(indexes)} 个音符设为 {self.duration_choice_var.get()}",
        )

    def _duration_adjust_step(self) -> int:
        return self._snap_ticks() or self._duration_ticks()

    def _adjust_selected_note_durations(self, delta_ticks: int, action: str) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = self._selected_note_indexes_for_edit()
        if not indexes:
            return

        delta_ticks = int(delta_ticks)
        if delta_ticks == 0:
            self._set_status_and_log("时值步长为 0")
            return

        snapshot = self._capture_undo_snapshot(f"{action}选中音符")
        changed = False
        limited = 0
        for index in indexes:
            note = self.notes[index]
            old_end = note.end
            new_end = note.end + delta_ticks
            if new_end <= note.start:
                new_end = note.start + 1
                limited += 1
            if new_end != old_end:
                note.end = new_end
                changed = True

        status = (
            f"已{action} {len(indexes)} 个音符：{self._format_note_duration(abs(delta_ticks))}"
        )
        if limited:
            status += f"（{limited} 个已到最短长度）"
        self._finish_selected_note_edit(snapshot, changed, status)

    def lengthen_selected_notes(self) -> None:
        self._adjust_selected_note_durations(self._duration_adjust_step(), "拉长")

    def shrink_selected_notes(self) -> None:
        self._adjust_selected_note_durations(-self._duration_adjust_step(), "缩短")

    def set_selected_notes_to_current_velocity(self) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = self._selected_note_indexes_for_edit()
        if not indexes:
            return

        try:
            velocity = int(self.velocity_var.get())
        except (tk.TclError, ValueError):
            velocity = 80
        velocity = max(1, min(127, velocity))
        snapshot = self._capture_undo_snapshot("设置选中音符力度")
        changed = False
        for index in indexes:
            if self.notes[index].velocity != velocity:
                self.notes[index].velocity = velocity
                changed = True

        self._finish_selected_note_edit(
            snapshot,
            changed,
            f"已把 {len(indexes)} 个音符力度设为 {velocity}",
        )

    def toggle_selected_notes_mute(self) -> None:
        indexes = self._valid_selected_note_indexes()
        if not indexes:
            self._set_status_and_log("请先选中要静音/取消静音的音符")
            return
        snapshot = self._capture_undo_snapshot("切换选中音符静音")
        for idx in indexes:
            self.notes[idx].muted = not self.notes[idx].muted
        self._finish_selected_note_edit(snapshot, True,
                                        f"已切换 {len(indexes)} 个音符的静音状态")

    def unmute_all_notes(self) -> None:
        if not self.notes:
            return
        muted = [i for i, n in enumerate(self.notes) if n.muted]
        if not muted:
            self._set_status_and_log("没有静音的音符")
            return
        snapshot = self._capture_undo_snapshot("取消全部音符静音")
        for idx in muted:
            self.notes[idx].muted = False
        self._finish_selected_note_edit(
            snapshot, True, f"已取消 {len(muted)} 个音符的静音",
        )

    def move_selected_notes_to_playhead(self) -> None:
        if not self.editor or self.track_index is None:
            return
        indexes = self._selected_note_indexes_for_edit()
        if not indexes:
            return

        anchor = min(self.notes[index].start for index in indexes)
        target = self._snap_tick(self.playhead_tick)
        delta = target - anchor
        if anchor + delta < 0:
            delta = -anchor

        snapshot = self._capture_undo_snapshot("移动选中音符到播放头")
        changed = delta != 0
        if changed:
            for index in indexes:
                self.notes[index].start += delta
                self.notes[index].end += delta

        self._finish_selected_note_edit(
            snapshot,
            changed,
            f"已把 {len(indexes)} 个音符移动到 {self._format_tick_position(target)}",
        )

    def transpose_current_track(self) -> None:
        if not self.editor or self.track_index is None:
            return
        semitones = int(self.transpose_var.get())
        self._push_undo_snapshot("移调")
        for note in self.notes:
            note.note = max(0, min(127, note.note + semitones))
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._set_status_and_log(f"轨道 {self.track_index} 已移调 {semitones} 个半音")

    def quantize_current_track(self) -> None:
        if not self.editor or self.track_index is None:
            return
        step = self._snap_ticks()
        if step is None:
            self._set_status_and_log("当前吸附模式为关闭，不能量化")
            return
        self._push_undo_snapshot("量化")
        for note in self.notes:
            start = self._snap_tick(note.start)
            end = self._snap_tick(note.end)
            if end <= start:
                end = start + step
            note.start = start
            note.end = end
        self.track_dirty = True
        self._commit_notes_to_editor(mark_dirty=True)
        self._draw_piano_roll()
        self._refresh_messages()
        self._set_status_and_log(f"轨道 {self.track_index} 已量化到 {self.quantize_choice_var.get()}")

    def _snap_tick(self, tick: int) -> int:
        step = self._snap_ticks()
        if step is None:
            return max(0, int(round(tick)))
        return int(round(tick / step) * step)

    def _next_snap_after(self, tick: int, step: int | None = None) -> int:
        step = step or self._snap_ticks()
        tick = max(0, int(tick))
        if step is None:
            return tick + 1
        return (tick // step + 1) * step

    def _previous_snap_before(self, tick: int, step: int | None = None) -> int:
        step = step or self._snap_ticks()
        tick = max(0, int(tick))
        if step is None:
            return max(0, tick - 1)
        return max(0, ((tick - 1) // step) * step)

    def zoom_in(self, center_x: float | None = None) -> None:
        self._zoom_canvas(1.25, center_x=center_x)

    def zoom_out(self, center_x: float | None = None) -> None:
        self._zoom_canvas(1 / 1.25, center_x=center_x)

    def _zoom_canvas(self, factor: float, center_x: float | None = None) -> None:
        old_pixels_per_tick = self.pixels_per_tick
        new_pixels_per_tick = max(0.02, min(1.0, old_pixels_per_tick * factor))
        if new_pixels_per_tick == old_pixels_per_tick:
            return

        if center_x is None:
            center_x = self.canvas.canvasx(max(1, self.canvas.winfo_width()) / 2)

        center_tick = max(0, (center_x - PIANO_WIDTH) / old_pixels_per_tick)
        # 鼠标在视口中的水平像素位置（缩放后要保持该 tick 仍在同一个 viewport x）
        viewport_mouse_x = center_x - self.canvas.canvasx(0)

        self.pixels_per_tick = new_pixels_per_tick
        self._draw_piano_roll()

        # 滚动以使 center_tick 在视口中保持在 viewport_mouse_x 位置
        try:
            x1, _, x2, _ = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            return

        view_width = max(1, self.canvas.winfo_width())
        total_width = max(view_width, x2 - x1)
        new_x = self._tick_to_x(center_tick)
        target_left = max(x1, min(x2 - view_width, new_x - viewport_mouse_x))
        self.canvas.xview_moveto((target_left - x1) / total_width if total_width > 0 else 0)
        self._redraw_visible_layers()

    def _center_canvas_on_tick(self, tick: float) -> None:
        try:
            x1, _, x2, _ = [float(value) for value in self.canvas.cget("scrollregion").split()]
        except ValueError:
            return

        view_width = max(1, self.canvas.winfo_width())
        total_width = max(view_width, x2 - x1)
        center_x = self._tick_to_x(tick)
        target_left = max(x1, min(x2 - view_width, center_x - view_width / 2))
        self.canvas.xview_moveto((target_left - x1) / total_width)
        self._redraw_visible_layers()

    def _commit_notes_to_editor(self, mark_dirty: bool) -> None:
        if not self.editor or self.track_index is None:
            return
        self.editor.replace_track_notes(self.track_index, self.notes)
        self._invalidate_note_view_index()
        self._invalidate_reference_note_cache(self.track_index)
        self._invalidate_meta_cache()
        self._invalidate_timing_cache()
        self.track_dirty = False
        if mark_dirty:
            self.dirty = True
        self._refresh_note_property_panel()


def launch_gui(file_path: str | None = None) -> None:
    root = tk.Tk()
    MidiEditorApp(root, file_path)
    root.mainloop()
