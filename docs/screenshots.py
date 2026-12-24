#!/usr/bin/env python3
"""Render the GUI against a fake mouse and save one PNG per tab.

Run under a throwaway X server so nothing pops up and no mouse is needed:
    xvfb-run -s '-screen 0 1280x900x24' python3 docs/screenshots.py [outdir]
Needs ImageMagick's `import` for the capture.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import x39


def demo_memory():
    c = x39.Config(bytes(x39.MEM_SIZE))
    c.active_profile = 0
    for p in range(5):
        for i, (on, lvl) in enumerate([(1, 8), (1, 16), (1, 32), (1, 48), (0, 64)]):
            c.set_dpi_stage(p, i, on, lvl)
        c.set_current_stage(p, 1)
        c.set_polling(p, 1000)
        c.set_lighting(p, mode='Breathing', color=(64, 140, 255), speed=4, brightness=3)
        defaults = ['Left click', 'Right click', 'Middle click', 'Fire (3× left click)', 'DPI +', 'DPI −',
                    'Back', 'Forward', 'Volume up', 'Volume down', 'Play/Pause', 'Next track']
        for slot, name in enumerate(defaults):
            c.set_button(p, slot, x39.MOUSE_ACTIONS[name])
        for slot in range(12, 18):
            c.set_button(p, slot, x39.key_code(str(slot - 11)))
        c.set_button(p, 18, x39.MOUSE_ACTIONS['Profile switch'])
        c.set_button(p, 22, x39.MOUSE_ACTIONS['Scroll up'])
        c.set_button(p, 23, x39.MOUSE_ACTIONS['Scroll down'])
        c.set_button(p, 9, x39.macro_code(0))
    c.set_macro(0, x39.combo_macro('c', ['Shift']))
    c.set_macro(1, x39.combo_macro('F5', ['Ctrl']))
    c.set_macro(2, x39.parse_macro('press h\ndelay 50\npress i'))
    return bytes(c.mem)


class FakeMouse:
    def __init__(self): self.mem = demo_memory()
    def read_memory(self): return self.mem
    def close(self): pass


x39.Mouse = FakeMouse
import x39gui


def shoot(win, path):
    win.update(); win.after(300); win.update()
    x, y, w, h = win.winfo_rootx(), win.winfo_rooty(), win.winfo_width(), win.winfo_height()
    subprocess.run(['import', '-window', 'root', '-crop', f'{w}x{h}+{x}+{y}', '+repage', path], check=True)
    print(path)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'screenshots')
    os.makedirs(out, exist_ok=True)
    app = x39gui.App()
    app.geometry('+0+0')
    # one unapplied edit on each of the Buttons and Macros tabs, to show how pending changes look
    app.pending_buttons[(0, 11)] = x39.macro_code(1)
    app.pending_macros[2] = 'press h\ndelay 50\npress i\ndelay 50\npress Enter'
    app.refresh(); app.refresh_macros()
    nb = app.nb
    for i, tab in enumerate(nb.tabs()):
        nb.select(tab)
        shoot(app, os.path.join(out, f'{i + 1}-{nb.tab(tab, "text").lower()}.png'))

    def shoot_dialog():
        d = next(w for w in app.winfo_children() if isinstance(w, x39gui.ButtonDialog))
        d.geometry('+40+40'); shoot(d, os.path.join(out, '5-button-dialog.png')); d.destroy()
    app.after(500, shoot_dialog)
    x39gui.ButtonDialog(app, 'Side button 4', x39.macro_code(0))
    app.destroy()


if __name__ == '__main__':
    main()
