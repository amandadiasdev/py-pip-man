import os
import sys
import subprocess
from tkinter import messagebox

def open_file(path):
    """
    Opens a file using the operating system's default application.

    Detects the current platform and uses the appropriate system call
    to open the specified file. Displays an error message if the
    operation fails.
    """
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
    except OSError as error:
        messagebox.showerror("Error opening file", str(error))

