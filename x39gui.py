#!/usr/bin/env python3
"""Simple GUI for the Temu X-39 Pro (36b7:fd13): DPI, lighting, button remapping, macros, polling rate."""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox, colorchooser, filedialog
import x39

DPI_UNIT = 100  # raw level -> DPI (uncalibrated estimate)

# dark navy palette: window, cards, input fields, hover; accent blue for selection and the main action
BG, CARD, FIELD, HOVER = '#0b1220', '#121b2e', '#1a2540', '#223052'
BORDER, TEXT, MUTED, ACCENT = '#26365a', '#e4eaf6', '#8394b8', '#4f8cff'
ACCENT_HOVER, ACCENT_DOWN, PENDING, DISABLED = '#6a9fff', '#3d76e0', '#f5b84a', '#4a5878'


def apply_theme(root):
    """ttk 'clam' recoloured navy, plus option-database defaults for the classic Tk widgets and dialogs."""
    families = set(tkfont.families(root))
    family = next((f for f in ('Inter', 'Cantarell', 'Noto Sans', 'DejaVu Sans') if f in families), None)
    for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont', 'TkCaptionFont'):
        f = tkfont.nametofont(name)
        f.configure(size=10, **({'family': family} if family else {}))
    tkfont.nametofont('TkFixedFont').configure(size=10)
    base = tkfont.nametofont('TkDefaultFont').actual()['family']
    root.fonts = {'title': tkfont.Font(root, family=base, size=16, weight='bold'),
                  'bold': tkfont.Font(root, family=base, size=10, weight='bold'),
                  'small': tkfont.Font(root, family=base, size=9)}

    root.configure(bg=BG)
    for opt, val in {'*Background': CARD, '*Foreground': TEXT, '*selectBackground': ACCENT,
                     '*selectForeground': '#ffffff', '*activeBackground': FIELD, '*activeForeground': TEXT,
                     '*highlightBackground': CARD, '*highlightColor': ACCENT, '*insertBackground': TEXT,
                     '*troughColor': FIELD, '*Entry.Background': FIELD, '*Listbox.Background': FIELD,
                     '*Text.Background': FIELD, '*disabledForeground': DISABLED,
                     '*TCombobox*Listbox.background': FIELD, '*TCombobox*Listbox.foreground': TEXT,
                     '*TCombobox*Listbox.selectBackground': ACCENT, '*TCombobox*Listbox.relief': 'flat'}.items():
        root.option_add(opt, val)

    s = ttk.Style(root); s.theme_use('clam')
    s.configure('.', background=CARD, foreground=TEXT, fieldbackground=FIELD, bordercolor=BORDER,
                lightcolor=FIELD, darkcolor=FIELD, troughcolor=FIELD, focuscolor=ACCENT, arrowcolor=MUTED,
                selectbackground=ACCENT, selectforeground='#ffffff', insertcolor=TEXT, relief='flat')
    s.map('.', foreground=[('disabled', DISABLED)])
    s.configure('TFrame', background=CARD)
    s.configure('App.TFrame', background=BG)
    s.configure('Rule.TFrame', background=BORDER)
    s.configure('TLabel', background=CARD)
    s.configure('App.TLabel', background=BG, foreground=MUTED)
    s.configure('Title.TLabel', background=BG, font=root.fonts['title'])
    s.configure('Subtitle.TLabel', background=BG, foreground=MUTED)
    s.configure('Status.TLabel', background=BG, foreground=MUTED, font=root.fonts['small'])
    s.configure('Muted.TLabel', foreground=MUTED, font=root.fonts['small'])
    s.configure('Head.TLabel', foreground=MUTED, font=root.fonts['small'])
    s.configure('Section.TLabel', font=root.fonts['bold'])
    s.configure('Field.TLabel', background=FIELD, padding=(8, 4))
    s.configure('Pending.Field.TLabel', foreground=PENDING)

    s.configure('TButton', background=FIELD, foreground=TEXT, bordercolor=BORDER, lightcolor=FIELD,
                darkcolor=FIELD, padding=(14, 5), width=-8, focusthickness=0)
    s.map('TButton', background=[('disabled', CARD), ('pressed', BORDER), ('active', HOVER)],
          lightcolor=[('disabled', CARD), ('active', HOVER)], darkcolor=[('disabled', CARD), ('active', HOVER)],
          bordercolor=[('disabled', FIELD), ('focus', ACCENT)])
    s.configure('Accent.TButton', background=ACCENT, foreground='#ffffff', bordercolor=ACCENT,
                lightcolor=ACCENT, darkcolor=ACCENT, font=root.fonts['bold'])
    s.map('Accent.TButton', background=[('pressed', ACCENT_DOWN), ('active', ACCENT_HOVER)],
          lightcolor=[('active', ACCENT_HOVER)], darkcolor=[('active', ACCENT_HOVER)],
          bordercolor=[('focus', ACCENT_HOVER)])
    s.configure('Ghost.TButton', background=BG, bordercolor=BORDER, lightcolor=BG, darkcolor=BG)
    s.configure('Small.TButton', padding=(10, 2), width=0)

    for w in ('TCheckbutton', 'TRadiobutton'):
        s.configure(w, background=CARD, indicatorbackground=FIELD, indicatorforeground='#ffffff',
                    upperbordercolor=BORDER, lowerbordercolor=BORDER, indicatormargin=(0, 0, 6, 0))
        s.map(w, background=[('active', CARD)],
              indicatorbackground=[('selected', ACCENT), ('active', HOVER)],
              upperbordercolor=[('selected', ACCENT)], lowerbordercolor=[('selected', ACCENT)])

    for w in ('TCombobox', 'TSpinbox'):
        s.configure(w, fieldbackground=FIELD, background=FIELD, foreground=TEXT, bordercolor=BORDER,
                    lightcolor=FIELD, darkcolor=FIELD, arrowcolor=MUTED, padding=(6, 3))
        s.map(w, fieldbackground=[('readonly', FIELD)], background=[('active', HOVER), ('readonly', FIELD)],
              bordercolor=[('focus', ACCENT), ('active', ACCENT)], arrowcolor=[('active', TEXT)],
              selectbackground=[('readonly', FIELD)], selectforeground=[('readonly', TEXT)],
              foreground=[('readonly', TEXT)])

    s.configure('Horizontal.TScale', background=ACCENT, troughcolor=FIELD, bordercolor=BORDER,
                lightcolor=ACCENT, darkcolor=ACCENT, sliderlength=18, gripcount=0)
    s.map('Horizontal.TScale', background=[('active', ACCENT_HOVER)], lightcolor=[('active', ACCENT_HOVER)])

    s.configure('TNotebook', background=BG, bordercolor=CARD, lightcolor=CARD, darkcolor=CARD,
                tabmargins=(0, 0, 0, 0))
    s.configure('TNotebook.Tab', background=BG, foreground=MUTED, bordercolor=BG, lightcolor=BG,
                darkcolor=BG, padding=(20, 8), font=root.fonts['bold'])
    s.map('TNotebook.Tab', background=[('selected', CARD), ('active', '#101830')],
          foreground=[('selected', TEXT), ('active', TEXT)], lightcolor=[('selected', CARD)],
          bordercolor=[('selected', CARD)], darkcolor=[('selected', CARD)], expand=[('selected', (0, 0, 0, 0))])
    # flat tabs: drop clam's focus ring around the tab label
    s.layout('TNotebook.Tab', [('Notebook.tab', {'sticky': 'nswe', 'children': [
        ('Notebook.padding', {'side': 'top', 'sticky': 'nswe', 'children': [
            ('Notebook.label', {'side': 'top', 'sticky': ''})]})]})])


def tk_field(widget):
    """Colours for classic Tk input widgets (Listbox, Text) to match the ttk fields."""
    widget.configure(bg=FIELD, fg=TEXT, relief='flat', borderwidth=0, highlightthickness=1,
                     highlightbackground=BORDER, highlightcolor=ACCENT, selectbackground=ACCENT,
                     selectforeground='#ffffff')


def section(parent, title, note=None, row=0, columnspan=1, top=0):
    """Bold heading with an optional muted note under it, gridded across the parent."""
    ttk.Label(parent, text=title, style='Section.TLabel').grid(row=row, column=0, columnspan=columnspan,
                                                                 sticky='w', pady=(top, 0))
    if note:
        ttk.Label(parent, text=note, style='Muted.TLabel', justify='left').grid(
            row=row + 1, column=0, columnspan=columnspan, sticky='w', pady=(2, 0))
    ttk.Frame(parent, style='Rule.TFrame', height=1).grid(row=row + 2, column=0, columnspan=columnspan,
                                                          sticky='ew', pady=(8, 10))


def int_scale(parent, var, lo, hi, left, right):
    """ttk.Scale snapping to whole steps, between two small end labels."""
    f = ttk.Frame(parent)
    ttk.Label(f, text=left, style='Muted.TLabel', width=6).pack(side='left')
    ttk.Scale(f, from_=lo, to=hi, orient='horizontal', variable=var, length=200,
              command=lambda v: var.set(round(float(v)))).pack(side='left', padx=8)
    ttk.Label(f, text=right, style='Muted.TLabel').pack(side='left')
    return f


class ButtonDialog(tk.Toplevel):
    """Pick a mouse action, a keyboard key or a macro for one button slot."""
    def __init__(self, master, title, code):
        super().__init__(master)
        self.title(title); self.resizable(False, False); self.result = None
        self.configure(bg=CARD)
        kinds = {x39.KEY_CODE: 'key', x39.MACRO_CODE: 'macro'}
        self.kind = tk.StringVar(value=kinds.get(code[0], 'mouse'))
        frm = ttk.Frame(self, padding=18); frm.pack(fill='both')
        section(frm, title, 'Choose what this button does.', columnspan=5)

        ttk.Radiobutton(frm, text='Mouse / media action', variable=self.kind, value='mouse').grid(row=3, column=0, sticky='w')
        self.action = ttk.Combobox(frm, values=list(x39.MOUSE_ACTIONS), state='readonly', width=24)
        self.action.grid(row=3, column=1, columnspan=4, sticky='w', pady=3, padx=(12, 0))
        current = x39.describe_button(code)
        self.action.set(current if current in x39.MOUSE_ACTIONS else 'Left click')

        ttk.Radiobutton(frm, text='Keyboard key', variable=self.kind, value='key').grid(row=4, column=0, sticky='w')
        self.key = ttk.Combobox(frm, values=list(x39.HID_KEYS), state='readonly', width=12)
        self.key.grid(row=4, column=1, sticky='w', pady=3, padx=(12, 0))
        self.key.set(x39.HID_NAMES.get(code[2], 'a') if code[0] == x39.KEY_CODE else 'a')
        ttk.Radiobutton(frm, text='Macro', variable=self.kind, value='macro').grid(row=5, column=0, sticky='w')
        self.macro = ttk.Combobox(frm, values=[f'Macro {i + 1}' for i in range(x39.MACRO_COUNT)], state='readonly', width=12)
        self.macro.grid(row=5, column=1, sticky='w', pady=3, padx=(12, 0))
        is_macro = code[0] == x39.MACRO_CODE and code[1] < x39.MACRO_COUNT
        self.macro.current(code[1] if is_macro else 0)
        ttk.Label(frm, text='times').grid(row=5, column=3, sticky='e', padx=(10, 6))
        self.times = tk.IntVar(value=code[2] if is_macro and code[2] else 1)
        ttk.Spinbox(frm, from_=1, to=255, textvariable=self.times, width=4).grid(row=5, column=4, sticky='w')
        ttk.Label(frm, text='Key combos such as Shift+c need a macro (Macros tab): the mouse\n'
                            'sends only one key per button.', style='Muted.TLabel', justify='left'
                  ).grid(row=6, column=0, columnspan=5, sticky='w', pady=(12, 0))

        btns = ttk.Frame(frm); btns.grid(row=7, column=0, columnspan=5, sticky='e', pady=(16, 0))
        ttk.Button(btns, text='OK', style='Accent.TButton', command=self.ok).pack(side='right')
        ttk.Button(btns, text='Cancel', command=self.destroy).pack(side='right', padx=8)
        self.transient(master); self.grab_set(); self.wait_window()

    def ok(self):
        if self.kind.get() == 'mouse':
            self.result = x39.MOUSE_ACTIONS[self.action.get()]
        elif self.kind.get() == 'key':
            self.result = x39.key_code(self.key.get())
        else:
            try:
                times = self.times.get()
            except tk.TclError:
                times = 0
            if not 1 <= times <= 255:
                messagebox.showerror('Invalid setting', 'Times must be 1–255.', parent=self); return
            self.result = x39.macro_code(self.macro.current(), times)
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('X-39 Pro Configurator'); self.resizable(False, False)
        apply_theme(self)
        self.mouse = x39.Mouse()
        self.backed_up = False

        top = ttk.Frame(self, style='App.TFrame', padding=(20, 16, 20, 14)); top.pack(fill='x')
        heading = ttk.Frame(top, style='App.TFrame'); heading.pack(side='left')
        ttk.Label(heading, text='X-39 Pro', style='Title.TLabel').pack(anchor='w')
        ttk.Label(heading, text='36b7:fd13 · settings stored on the mouse', style='Subtitle.TLabel').pack(anchor='w')
        profiles = [f'Profile {i + 1}' for i in range(5)]
        self.active = ttk.Combobox(top, values=profiles, state='readonly', width=10)
        self.active.pack(side='right')
        ttk.Label(top, text='Active', style='App.TLabel').pack(side='right', padx=(18, 6))
        self.profile = ttk.Combobox(top, values=profiles, state='readonly', width=10)
        self.profile.pack(side='right'); self.profile.bind('<<ComboboxSelected>>', lambda e: self.refresh())
        ttk.Label(top, text='Editing', style='App.TLabel').pack(side='right', padx=(0, 6))

        self.nb = nb = ttk.Notebook(self); nb.pack(fill='both', padx=20)
        self.build_dpi(nb); self.build_lighting(nb); self.build_buttons(nb); self.build_macros(nb)

        bottom = ttk.Frame(self, style='App.TFrame', padding=(20, 14, 20, 16)); bottom.pack(fill='x')
        ttk.Button(bottom, text='Apply to mouse', style='Accent.TButton', command=self.apply).pack(side='right')
        ttk.Button(bottom, text='Reload', style='Ghost.TButton', command=self.load).pack(side='right', padx=8)
        ttk.Button(bottom, text='Exit', style='Ghost.TButton', command=self.quit_app).pack(side='right')
        ttk.Button(bottom, text='Restore backup…', style='Ghost.TButton', command=self.restore).pack(side='left')
        self.status = ttk.Label(bottom, style='Status.TLabel'); self.status.pack(side='left', padx=14)
        self.protocol('WM_DELETE_WINDOW', self.quit_app)
        self.bind('<Control-q>', lambda e: self.quit_app())
        self.load()

    # ---------- tabs ----------
    def build_dpi(self, nb):
        f = ttk.Frame(nb, padding=20); nb.add(f, text='DPI')
        section(f, 'DPI stages', 'The DPI button cycles through the stages that are on. Levels are raw 1–160;\n'
                                 'DPI is a rough estimate (level × 100), not calibrated.', columnspan=5)
        for col, head in enumerate(('STAGE', 'ON', 'LEVEL', '≈ DPI', 'CURRENT')):
            ttk.Label(f, text=head, style='Head.TLabel').grid(row=3, column=col, sticky='w', padx=(0, 28), pady=(0, 4))
        self.stage_vars, self.cur_stage = [], tk.IntVar()
        for i in range(5):
            on, val = tk.BooleanVar(), tk.IntVar()
            r = i + 4
            est = ttk.Label(f, width=7)
            val.trace_add('write', lambda *a, v=val, l=est: l.config(text=self._est(v)))
            ttk.Label(f, text=f'Stage {i + 1}').grid(row=r, column=0, sticky='w', padx=(0, 28), pady=3)
            ttk.Checkbutton(f, variable=on).grid(row=r, column=1, sticky='w')
            ttk.Spinbox(f, from_=1, to=160, textvariable=val, width=6).grid(row=r, column=2, sticky='w', padx=(0, 28))
            est.grid(row=r, column=3, sticky='w')
            ttk.Radiobutton(f, variable=self.cur_stage, value=i).grid(row=r, column=4, sticky='w')
            self.stage_vars.append((on, val))
        section(f, 'Polling rate', 'How often the mouse reports to the computer.', row=9, columnspan=5, top=22)
        self.poll = ttk.Combobox(f, values=[f'{hz} Hz' for hz in x39.POLLING_RATES], state='readonly', width=10)
        self.poll.grid(row=12, column=0, columnspan=3, sticky='w')
        f.columnconfigure(4, weight=1)

    def _est(self, var):
        try: return f'{var.get() * DPI_UNIT}'
        except tk.TclError: return '?'

    def build_lighting(self, nb):
        f = ttk.Frame(nb, padding=20); nb.add(f, text='Lighting')
        section(f, 'Lighting', 'Effect, colour and timing of the mouse LEDs for this profile.', columnspan=2)
        rows = {}
        for r, name in enumerate(('Mode', 'Colour', 'Speed', 'Brightness')):
            ttk.Label(f, text=name).grid(row=r + 3, column=0, sticky='w', padx=(0, 28), pady=6)
            rows[name] = r + 3
        self.light_mode = ttk.Combobox(f, values=list(x39.LIGHT_MODES), state='readonly', width=18)
        self.light_mode.grid(row=rows['Mode'], column=1, sticky='w')
        col = ttk.Frame(f); col.grid(row=rows['Colour'], column=1, sticky='w')
        self.color_btn = tk.Frame(col, width=44, height=26, cursor='hand2', highlightthickness=1,
                                  highlightbackground=BORDER, highlightcolor=BORDER)
        self.color_btn.pack(side='left'); self.color_btn.bind('<Button-1>', lambda e: self.pick_color())
        self.color_hex = ttk.Label(col, width=8); self.color_hex.pack(side='left', padx=10)
        ttk.Button(col, text='Choose…', style='Small.TButton', command=self.pick_color).pack(side='left')
        self.color = (255, 0, 0)
        # The firmware's speed byte runs 1 = fastest .. 8 = slowest; shown here as slow -> fast.
        # Brightness: 0 = off, 1-3 = dim..bright; values above 3 look the same as 3 (tested on the mouse).
        self.speed, self.bright = tk.IntVar(), tk.IntVar()
        int_scale(f, self.speed, 1, 8, 'slow', 'fast').grid(row=rows['Speed'], column=1, sticky='w')
        int_scale(f, self.bright, 1, 3, 'dim', 'bright').grid(row=rows['Brightness'], column=1, sticky='w')
        f.columnconfigure(1, weight=1)

    def pick_color(self):
        c = colorchooser.askcolor(color='#%02x%02x%02x' % self.color, parent=self)[0]
        if c:
            self.color = tuple(int(x) for x in c); self._show_color()

    def _show_color(self):
        hexc = '#%02x%02x%02x' % self.color
        self.color_btn.config(bg=hexc); self.color_hex.config(text=hexc.upper())

    def build_buttons(self, nb):
        f = ttk.Frame(nb, padding=20); nb.add(f, text='Buttons')
        section(f, 'Button mapping', 'Changed buttons are marked * until applied. Left click cannot be remapped.',
                columnspan=7)
        self.button_labels = {}
        for row, (slot, name) in enumerate(x39.BUTTON_SLOTS):
            col = 0 if row < 11 else 4; r = row % 11 + 3
            ttk.Label(f, text=name).grid(row=r, column=col, sticky='w', padx=(0, 12), pady=2)
            lbl = ttk.Label(f, width=18, style='Field.TLabel'); lbl.grid(row=r, column=col + 1, sticky='ew', pady=2)
            b = ttk.Button(f, text='Edit', style='Small.TButton', command=lambda s=slot, n=name: self.edit_button(s, n))
            b.grid(row=r, column=col + 2, padx=(6, 0), sticky='ns', pady=2)
            if slot == 0:
                b.state(['disabled'])  # never remap left click away: avoids locking yourself out
            self.button_labels[slot] = lbl
        f.columnconfigure(3, minsize=28)
        self.pending_buttons = {}

    def _show_button(self, slot, code, pending):
        self.button_labels[slot].config(text=x39.describe_button(code) + (' *' if pending else ''),
                                        style='Pending.Field.TLabel' if pending else 'Field.TLabel')

    def edit_button(self, slot, name):
        p = self.profile.current()
        d = ButtonDialog(self, name, self.pending_buttons.get((p, slot), self.cfg.button(p, slot)))
        if d.result:
            self.pending_buttons[(p, slot)] = d.result
            self._show_button(slot, d.result, True)

    def build_macros(self, nb):
        f = ttk.Frame(nb, padding=20); nb.add(f, text='Macros')
        section(f, 'Macros', 'Shared by all profiles. Assign one to a button on the Buttons tab.', columnspan=2)
        self.macro_list = tk.Listbox(f, height=15, width=32, exportselection=False, activestyle='none',
                                     font='TkFixedFont')
        tk_field(self.macro_list)
        self.macro_list.grid(row=3, column=0, rowspan=3, sticky='ns', padx=(0, 16))
        self.macro_list.bind('<<ListboxSelect>>', lambda e: self.select_macro())
        self.macro_text = tk.Text(f, width=30, height=11, undo=True, font='TkFixedFont', padx=8, pady=6)
        tk_field(self.macro_text)
        self.macro_text.grid(row=3, column=1, sticky='nsew')
        self.macro_text.bind('<<Modified>>', self._macro_edited)
        ttk.Label(f, text='One event per line: down <key>, up <key>,\npress <key> (down + up), delay <ms>.\n'
                          'Keys as on the Buttons tab, e.g. Shift, c, F5.', style='Muted.TLabel', justify='left'
                  ).grid(row=4, column=1, sticky='nw', pady=(6, 10))
        combo = ttk.Frame(f); combo.grid(row=5, column=1, sticky='sw')
        ttk.Label(combo, text='Key combo', style='Head.TLabel').grid(row=0, column=0, columnspan=4, sticky='w')
        self.combo_mods = {}
        for i, name in enumerate(x39.MODIFIER_KEYS):
            v = tk.BooleanVar(value=name == 'Shift')
            ttk.Checkbutton(combo, text=name, variable=v).grid(row=1, column=i, sticky='w', padx=(0, 10), pady=4)
            self.combo_mods[name] = v
        self.combo_key = ttk.Combobox(combo, values=list(x39.HID_KEYS), state='readonly', width=8)
        self.combo_key.grid(row=2, column=0, columnspan=2, sticky='w'); self.combo_key.set('a')
        ttk.Button(combo, text='Fill', style='Small.TButton', command=self.fill_combo).grid(
            row=2, column=2, columnspan=2, sticky='nsw')
        f.columnconfigure(1, weight=1)
        self.pending_macros, self.macro_sel = {}, 0

    def _macro_events(self, n):
        return self.pending_macros.get(n, x39.format_macro(self.cfg.macro(n)))

    def refresh_macros(self):
        for n in range(x39.MACRO_COUNT):
            try:
                text = x39.describe_macro(x39.parse_macro(self._macro_events(n)))
            except ValueError:
                text = '(invalid)'
            label = f' {n + 1:>2}   {text[:24]}' + (' *' if n in self.pending_macros else '')
            if self.macro_list.size() > n: self.macro_list.delete(n)
            self.macro_list.insert(n, label)
            self.macro_list.itemconfig(n, foreground=PENDING if n in self.pending_macros else TEXT)
        if self.macro_sel is not None:
            self.macro_list.selection_set(self.macro_sel)

    def select_macro(self):
        sel = self.macro_list.curselection()
        if not sel: return
        self.macro_sel = sel[0]
        self.macro_text.delete('1.0', 'end'); self.macro_text.insert('1.0', self._macro_events(self.macro_sel))
        self.macro_text.edit_modified(False)

    def _macro_edited(self, _event):
        if not self.macro_text.edit_modified() or self.macro_sel is None: return
        self.macro_text.edit_modified(False)
        n, text = self.macro_sel, self.macro_text.get('1.0', 'end-1c')
        if text.strip() == x39.format_macro(self.cfg.macro(n)):
            self.pending_macros.pop(n, None)
        else:
            self.pending_macros[n] = text
        self.refresh_macros()

    def fill_combo(self):
        if self.macro_sel is None:
            messagebox.showinfo('Macros', 'Pick a macro slot first.'); return
        mods = [m for m, v in self.combo_mods.items() if v.get()]
        self.macro_text.delete('1.0', 'end')
        self.macro_text.insert('1.0', x39.format_macro(x39.combo_macro(self.combo_key.get(), mods)))

    # ---------- data ----------
    def load(self):
        try:
            self.mem = self.mouse.read_memory()
        except Exception as e:
            messagebox.showerror('Read failed', str(e)); return
        self.cfg = x39.Config(self.mem)
        self.pending_buttons, self.pending_macros = {}, {}
        if self.profile.current() < 0:
            self.profile.current(self.cfg.active_profile)
        self.active.current(self.cfg.active_profile)
        self.refresh(); self.refresh_macros(); self.select_macro()
        self.set_status('Loaded settings from mouse.')

    def refresh(self):
        p = self.profile.current()
        for (on, val), (en, x, _y) in zip(self.stage_vars, self.cfg.dpi_stages(p)):
            on.set(en); val.set(x)
        self.cur_stage.set(self.cfg.current_stage(p))
        self.poll.set(f'{self.cfg.polling(p)} Hz')
        l = self.cfg.lighting(p)
        self.light_mode.set(l['mode']); self.color = l['color']; self._show_color()
        self.speed.set(9 - min(max(l['speed'], 1), 8)); self.bright.set(min(max(l['brightness'], 1), 3))
        for slot in self.button_labels:
            self._show_button(slot, self.pending_buttons.get((p, slot), self.cfg.button(p, slot)),
                              (p, slot) in self.pending_buttons)

    def collect(self):
        """Edits on screen (current profile) + pending button edits -> new memory image."""
        new = x39.Config(self.mem); p = self.profile.current()
        stages = [(on.get(), val.get()) for on, val in self.stage_vars]
        if not any(on for on, _ in stages): raise ValueError('At least one DPI stage must be on.')
        if not stages[self.cur_stage.get()][0]: raise ValueError('The current DPI stage must be switched on.')
        for i, (on, val) in enumerate(stages):
            if not 1 <= val <= 160: raise ValueError(f'DPI level for stage {i + 1} must be 1–160.')
            new.set_dpi_stage(p, i, on, val)
        new.set_current_stage(p, self.cur_stage.get())
        new.set_polling(p, int(self.poll.get().split()[0]))
        if self.light_mode.get() in x39.LIGHT_MODES:
            new.set_lighting(p, mode=self.light_mode.get())
        new.set_lighting(p, color=self.color, speed=9 - self.speed.get(), brightness=self.bright.get())
        for (bp, slot), code in self.pending_buttons.items():
            new.set_button(bp, slot, code)
        for n, text in self.pending_macros.items():
            try:
                new.set_macro(n, x39.parse_macro(text))
            except ValueError as e:
                raise ValueError(f'Macro {n + 1}: {e}')
        new.active_profile = self.active.current()
        return bytes(new.mem)

    def apply(self):
        try:
            new = self.collect()
        except (ValueError, tk.TclError) as e:
            messagebox.showerror('Invalid setting', str(e)); return
        if new == self.mem:
            self.set_status('Nothing changed.'); return
        try:
            if not self.backed_up:
                x39.backup(self.mem, 'before-gui'); self.backed_up = True
            n = self.mouse.write_changes(self.mem, new)
            if new[x39.ACTIVE_PROFILE] != self.mem[x39.ACTIVE_PROFILE]:
                self.mouse.apply_profile_switch()
        except Exception as e:
            messagebox.showerror('Write failed', f'{e}\n\nUse "Restore backup…" if the mouse misbehaves.'); return
        self.load(); self.set_status(f'Applied ({n} write{"s" * (n != 1)}, verified).')

    def restore(self):
        path = filedialog.askopenfilename(parent=self, initialdir=x39.BACKUP_DIR, title='Restore backup',
                                          filetypes=[('Backups', '*.bin')])
        if not path: return
        data = open(path, 'rb').read()
        if len(data) < x39.CONFIG_SIZE:
            messagebox.showerror('Restore', 'Not a full settings backup (made by this tool).'); return
        # backups made before macro support stop at 0x480; their last 8 bytes are macro 1's start, so skip them
        data = data[:x39.MEM_SIZE] if len(data) >= x39.MEM_SIZE else data[:x39.CONFIG_SIZE]
        if not messagebox.askyesno('Restore', f'Write {path.split("/")[-1]} to the mouse?'): return
        try:
            n = self.mouse.write_changes(self.mem, data)
        except Exception as e:
            messagebox.showerror('Restore failed', str(e)); return
        self.load(); self.set_status(f'Restored backup ({n} writes, verified).')

    def set_status(self, text):
        self.status.config(text=text)

    def quit_app(self):
        try:
            unsaved = self.collect() != self.mem
        except (ValueError, tk.TclError):
            unsaved = True
        if unsaved and not messagebox.askyesno('Exit', 'You have changes that are not applied to the mouse.\nExit anyway?'):
            return
        self.mouse.close()
        self.destroy()


if __name__ == '__main__':
    App().mainloop()
