"""Another program with a text field. What is typed there goes to a file."""
import sys, tkinter as tk
r = tk.Tk(); r.title("Other"); r.geometry("420x300+1430+200"); t = tk.Text(r); t.pack(); t.focus_set(); f = sys.argv[1]
def save(*_): open(f, "w").write(t.get("1.0", "end-1c")); r.after(100, save)
save(); r.bind("<FocusIn>", lambda e: t.focus_set()); r.mainloop()
