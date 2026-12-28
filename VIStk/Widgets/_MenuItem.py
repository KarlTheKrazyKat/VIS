from tkinter import *
from tkinter import ttk
import os
import sys
from VIStk.Structures._Project import *
from VIStk.Structures._Group import Group

class MenuItem(Button):
    """Each item in the menu is created from the corresponding .json file. Each path should be given relative to xyz/WOM/
    """
    def __init__(self,parent:Frame|Toplevel|LabelFrame|Tk,path,nav,*args,project:Project=None,**kwargs):
        """Create an item in a row on the menu
        Args:
            root (Tk): Master root for destruction on redirect
            _root (Toplevel): Toplevel object to create menu items in
            path (str): Name of .exe or absolute path to python script
            nav (str): Navigation character to click button
            project (Project): The project to find *path* in; loaded here if not
                given, which reads `project.json`
        """
        super().__init__(master=parent, *args, **kwargs)
        self.root = parent.winfo_toplevel()
        self.path = path
        self.nav = nav
        self.config(command = self.itemPath)
        enter = lambda event: event.widget.configure(background="dodger blue")
        leave = lambda event: event.widget.configure(background="gray94")
        self.bind("<Enter>", enter)
        self.bind("<Leave>", leave)
        #self.button.pack()

        scr = (project or Project()).Groups[Group.ALL].get(self.path)
        if scr is not None:
            self.screen = scr
            """The `Screen` to load upon clicking"""
        else:
            self.screen = None
            """The `Screen` to load upon clicking"""

    def itemPath(self):
        """Opens the given path or exe for the button
        """
        #Should have a more VIStk way to switch screens

        if not self.screen is None:
            self.root.destroy()
            self.screen.load()
            return
        if ".exe" in self.path:
            os.startfile(self.path)
        else:
            import subprocess
            subprocess.Popen([sys.executable, self.path])
        self.root.destroy()