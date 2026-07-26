try:
    import customtkinter as tk
    import tkinter
    import pyperclip
    import json
    import hashlib
    import sys
    import base64
    import datetime
    import cryptography
    from abc import ABC, abstractmethod
    from customtkinter import *
    from typing import Literal
    from typing import cast
    from pathlib import Path
    from cryptography.fernet import Fernet
    from tkinter.messagebox import showwarning
except (ImportError, ImportWarning) as e:
    print(e)
    import tkinter
    import sys

    def btn_command():
        def finish():
            [i.destroy() for i in window.winfo_children()]
            label = tkinter.Label(master=window, text="Готово")
            label.pack()

        import os
        # noinspection PyDeprecation
        os.system("pip install customtkinter pyperclip cryptography")
        finish()


    window = tkinter.Tk("Ошибка")
    window.geometry("400x100")
    label_1 = tkinter.Label(master=window, text="У тебя нет нужных библиотек")
    label_2 = tkinter.Label(master=window, text="Напиши в консоль \"pip install customtkinter pyperclip cryptography\"")
    label_3 = tkinter.Label(master=window, text="Или нажми на кнопку, и я сам всё поставлю")
    btn = tkinter.Button(master=window, text="Установить", command=btn_command)
    label_1.pack()
    label_2.pack()
    label_3.pack()
    btn.pack()
    window.mainloop()
    sys.exit()

# Если нужны конкретные значения, а не автоматические
FILE_NAME = None
BACKUP_FOLDER = None
path = Path.cwd().absolute()

if FILE_NAME is None:
    FILE_NAME = path / "passwords.encrypted"
if BACKUP_FOLDER is None:
    BACKUP_FOLDER = path / "backups"

class PasswordManager:
    data = {}
    passed = False
    password = ""
    authorization_mode = ""
    file_content = ""

    @classmethod
    def init(cls):
        with open(FILE_NAME, mode="ab+") as file:
            file.seek(0)
            file_bytes = file.read()
            if len(file_bytes) < 2:
                cls.authorization_mode = "register"
            else:
                cls.authorization_mode = "login"
            cls.file_content = file_bytes.decode("utf-8")
            backup_file_name = (Path(BACKUP_FOLDER) / f"backup-{datetime.datetime.now()}.txt".replace(" ", "-").replace(":", "-")).absolute()
            try:
                Path(BACKUP_FOLDER).mkdir()
            except FileExistsError:
                pass
            with open(backup_file_name, mode="w") as backup:
                backup.write(cls.file_content)

    @classmethod
    def load(cls, password):
        cls.password = cls.encrypt_password(password)
        content = cls.decrypt_content(cls.password, cls.file_content)
        cls.data = json.loads(content)

    @classmethod
    def save(cls):
        content = json.dumps(cls.data)
        content_encrypted = cls.encrypt_content(cls.password, content)
        with open(FILE_NAME, mode="w") as file:
            file.write(content_encrypted)

    @staticmethod
    def encrypt_password(password):
        sha256 = hashlib.sha256()
        sha256.update(password.encode('utf-8'))
        hex_hash = sha256.hexdigest()
        int_hash = int(hex_hash, 16)
        byte_hash = int_hash.to_bytes(32, "big")
        key = base64.urlsafe_b64encode(byte_hash)
        return key

    @staticmethod
    def encrypt_content(password, content: str):
        crypt = Fernet(password)
        content_bytes = content.encode('utf-8')
        encrypted_bytes = crypt.encrypt(content_bytes)
        encrypted = encrypted_bytes.decode('utf-8')
        return encrypted

    @staticmethod
    def decrypt_content(password, content):
        crypt = Fernet(password)
        decrypted_bytes = crypt.decrypt(content)
        decrypted = decrypted_bytes.decode('utf-8')
        return decrypted


class LoginWindow(tk.CTkToplevel):
    def __init__(self, master):
        super().__init__(master)
        PasswordManager.init()

        self.title("Вход в систему")
        self.geometry("400x200")
        self.resizable(width=False, height=False)

        frame = tk.CTkFrame(master=self)
        label_font = tk.CTkFont(size=30, weight="bold")
        button_continue = tk.CTkButton(master=frame, text="Продолжить")

        mode = PasswordManager.authorization_mode
        if mode == "login":
            label = tk.CTkLabel(frame, text="Авторизация", pady=30, padx=10, font=label_font)
            self.entry = tk.CTkEntry(frame, placeholder_text="Пароль", show="*")
            button_continue_command = self.button_command_login
        else:
            label = tk.CTkLabel(frame, text="Регистрация", pady=30, padx=10, font=label_font)
            self.entry = tk.CTkEntry(frame, placeholder_text="Придумай пароль")
            button_continue_command = self.button_command_register

        label.pack()
        button_continue.configure(command=button_continue_command)
        self.entry.bind("<Return>", lambda this: button_continue_command())
        self.entry.pack(pady=(10, 10))
        button_continue.pack(pady=(0, 10))

        frame.pack(pady=(10, 10), fill="both", padx=20)

    def button_command_register(self):
        entered_password = self.entry.get().strip()
        if 3 <= len(entered_password) <= 100:
            PasswordManager.password = PasswordManager.encrypt_password(entered_password)
            PasswordManager.passed = True
            self.withdraw()
            self.destroy()
        else:
            showwarning("Плохой пароль", "Используй хотя-бы 3 символа, зато можешь использовать любые символы")
            return

    def button_command_login(self):
        entered_password = self.entry.get().strip()
        try:
            PasswordManager.load(entered_password)
            self.withdraw()
            self.destroy()
        except (json.decoder.JSONDecodeError, cryptography.fernet.InvalidToken):
            showwarning("Ошибка", "Пароль неверный, или файл повреждён")
            return
        else:
            PasswordManager.passed = True


class MainWindow(tk.CTk):
    instance: "MainWindow"

    def __init__(self):
        super().__init__()
        MainWindow.instance = self

        self.title("Password Manager")
        self.geometry("768x454")
        self.resizable(width=False, height=False)

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.bind(
            "<MouseWheel>", lambda e: self._parent_canvas.yview_scroll(int(-1 * (e.delta / 120) * 30), "units"))

        self.records_search_entry = CTkEntry(master=self, placeholder_text="Найти", fg_color="#242424", border_color="#2b2b2b")
        self.records_search_entry.grid(row=0, column=0, padx=10, pady=(10, 0), sticky=tk.NSEW)
        self.records_search_entry.bind("<KeyRelease>", self.on_write_into_search_field)

        # Основные фреймы
        self.records_frame = RecordsMainFrame(master=self, width=192, height=346)
        self.records_frame.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")

        self.records_button_frame = RecordsManipulationFrame(master=self, width=192 + 22, height=30)
        self.records_button_frame.grid(row=2, column=0, padx=10, pady=(0, 10), sticky=tk.NSEW)

        SidebarManager.init(self)
        SidebarManager.show(SidebarFrameAbc)

        # self.sidebar_frame = tk.CTkScrollableFrame(master=self, width=492, height=346)
        # self.sidebar_frame.grid(row=1, column=1, padx=10, pady=10, sticky=tk.NSEW)

        self.sidebar_button_frame = CTkFrame(master=self, width=192 + 22, height=30)
        self.sidebar_button_frame.grid(row=2, column=1, padx=10, pady=(0, 10), sticky=tk.NSEW)

    def on_write_into_search_field(self, event: tkinter.Event):
        old_record = self.records_frame.focused_button
        old_selected = ""
        if not old_record is None:
            old_selected = old_record.cget("text")
        self.records_frame.unfocus_record()
        widget: CTkEntry = cast(CTkEntry, event.widget)
        self.records_frame.display_records(save_scrolling=False, _filter=widget.get())
        self.records_frame.focus_record_by_name(old_selected)

    def on_closing(self):
        PasswordManager.save()
        self.quit()

    @staticmethod
    def get_sidebar_frame():
        return SidebarManager.current


class RecordsMainFrame(CTkScrollableFrame):
    instance: "RecordsMainFrame" = None

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        RecordsMainFrame.instance = self

        self.master = master

        self.records = 0
        self.focused_button: RecordsMainFrame.RecordButton | None = None
        self.last_filter = ""
        self.last_data = {}

        self.display_records(save_scrolling=False)

    def display_records(self, save_scrolling=False, _filter=""):
        self.records = 0
        # для сохранения скоролинга
        canvas = self._parent_canvas
        scroll_y = canvas.canvasy(0)

        for widget in self.winfo_children():
            widget.destroy()

        data = PasswordManager.data.copy()
        if _filter:
            data = {k: v for k, v in PasswordManager.data.items() if _filter.lower() in k.lower()}
        self.last_filter = _filter
        self.last_data = data.copy()

        if len(data) == 0:
            label_text = "Нет записей" if not _filter else "Нет совпадений"
            label_noone_font = tk.CTkFont(size=15)
            label_noone = tk.CTkLabel(self, text=label_text, font=label_noone_font)
            label_noone.pack(pady=10)
        else:
            for record in data.items():
                self.add_record(record[0])

        self.update_idletasks()
        if save_scrolling:
            canvas.yview_moveto(scroll_y / canvas.bbox("all")[3])

    def add_record(self, name):
        index = self.records
        self.records += 1
        button = self.RecordButton(self, text=name, fg_color="#242424", text_color_disabled="#ffff00", width=182)
        button.grid(row=index, column=0, padx=(5, 10), pady=(5, 0), sticky=tk.NSEW)
        button.bind(
            "<MouseWheel>", lambda e: self._parent_canvas.yview_scroll(int(-1 * (e.delta / 120) * 30), "units"))

    def unfocus_record(self):
        self.focused_button = None
        frame_manipulation = RecordsManipulationFrame.instance
        frame_manipulation.unfocus_manipulation_buttons()
        SidebarManager.show(EmptySidebarFrame)

    def focus_record(self, button: "RecordButton"):
        if not self.focused_button is None:
            self.focused_button.on_press()
        self.focused_button = button
        frame_manipulation = RecordsManipulationFrame.instance
        frame_manipulation.focus_manipulation_buttons()
        SidebarManager.show(RecordInfoFrame, record_name=button.cget("text"))

    def focus_record_by_name(self, name: str):
        if not name:
            return None
        for widget in self.winfo_children():
            widget = cast(self.RecordButton, widget)
            if widget.cget("text") == name:
                widget.on_press()
                return widget
        return None

    class RecordButton(CTkButton):
        def __init__(self, master, **kwargs):
            super().__init__(master, **kwargs)

            self.pressed = False
            self.master = master
            self.text = kwargs.get("text")
            self.configure(command=self.on_press)

        def on_press(self):
            if self.pressed:
                self.pressed = False
                self.configure(text_color="white")
                RecordsMainFrame.instance.unfocus_record()
            else:
                self.pressed = True
                self.configure(text_color="yellow")
                RecordsMainFrame.instance.focus_record(self)


class RecordsManipulationFrame(CTkFrame):
    instance: "RecordsManipulationFrame" = None

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs),
        RecordsManipulationFrame.instance = self

        self.master = master

        self.button_new = self.ButtonNew(self, text="➕", height=15, width=32, fg_color="#242424")
        self.button_new.grid(row=0, column=0, padx=(7, 5), pady=(5, 0), sticky=tk.NSEW)

        self.button_delete = self.ButtonDelete(self, text="❌", height=15, width=32, fg_color="#242424")
        self.button_delete.grid(row=0, column=1, padx=5, pady=(5, 0), sticky=tk.NSEW)

        self.button_copy = self.ButtonCopy(self, text="⭕", height=15, width=32, fg_color="#242424")
        self.button_copy.grid(row=0, column=2, padx=5, pady=(5, 0), sticky=tk.NSEW)

        self.button_up = self.ButtonArrow(self, mode="up", text="↑", height=15, width=32, fg_color="#242424")
        self.button_up.grid(row=0, column=3, padx=5, pady=(5, 0), sticky=tk.NSEW)

        self.button_down = self.ButtonArrow(self, mode="down", text="↓", height=15, width=32, fg_color="#242424")
        self.button_down.grid(row=0, column=4, padx=5, pady=(5, 0), sticky=tk.NSEW)

        self.unfocus_manipulation_buttons()

    def focus_manipulation_buttons(self):
        self.button_delete.configure(state="normal")
        self.button_copy.configure(state="normal")
        self.button_up.configure(state="normal")
        self.button_down.configure(state="normal")
        # Кнопки с подтверждением
        self.button_delete.reset()
        self.button_copy.reset()
        # Кнопки, которые могут заблокироваться
        self.button_up.normalize()
        self.button_down.normalize()

    def unfocus_manipulation_buttons(self):
        self.button_delete.configure(state="disabled")
        self.button_copy.configure(state="disabled")
        self.button_up.configure(state="disabled")
        self.button_down.configure(state="disabled")
        self.button_delete.reset()
        self.button_copy.reset()

    class ButtonNew(CTkButton):
        def __init__(self, master, **kwargs):
            super().__init__(master, **kwargs)
            self.configure(command=self.on_press)

        @staticmethod
        def on_press():
            old_button = RecordsMainFrame.instance.focused_button
            if not old_button is None:
                old_button.on_press()
            SidebarManager.show(RecordEditorFrame)


    class ButtonDelete(CTkButton):
        def __init__(self, master, **kwargs):
            super().__init__(master, **kwargs)
            self.configure(command=self.on_press)
            self.first_pressed = False

        def on_press(self):
            if not self.first_pressed:
                self.first_pressed = True
                self.configure(fg_color="#c43333", hover_color="#992b2b")
            else:
                self.first_pressed = False
                self.reset()
                records_frame = RecordsMainFrame.instance
                button = records_frame.focused_button
                assert not button is None
                record_name = button.cget("text")
                del PasswordManager.data[record_name]
                records_frame.unfocus_record()
                records_frame.display_records(save_scrolling=True, _filter=records_frame.last_filter)

        def reset(self):
            self.first_pressed = False
            self.configure(fg_color="#242424", hover_color="#144870")

    class ButtonCopy(CTkButton):
        def __init__(self, master, **kwargs):
            super().__init__(master, **kwargs)
            self.configure(command=self.on_press)
            self.first_pressed = False

        def on_press(self):
            if not self.first_pressed:
                self.first_pressed = True
                self.configure(fg_color="#6aab29", hover_color="#548720")
            else:
                self.first_pressed = False
                self.reset()
                records_frame = RecordsMainFrame.instance
                button = cast(RecordsMainFrame.RecordButton, records_frame.focused_button)
                button.on_press()
                record_name = button.cget("text")
                SidebarManager.show(RecordEditorFrame)
                sidebar = cast(RecordEditorFrame, SidebarManager.current)
                sidebar.record_name_entry.delete(0, tk.END)
                sidebar.record_name_entry.insert(0, record_name)
                sidebar.record_name = record_name
                sidebar.remove_row()
                sidebar.remove_row()
                sidebar.load_rows_to_edit_record()

        def reset(self):
            self.first_pressed = False
            self.configure(fg_color="#242424", hover_color="#144870")

    class ButtonArrow(tk.CTkButton):
        def __init__(self, master, mode: Literal["up", "down"], **kwargs):
            kwargs["command"] = self.on_press
            super().__init__(master, **kwargs)
            self.master = master
            self.mode = mode

            if mode == "up":
                self.configure(text="↑")
            elif mode == "down":
                self.configure(text="↓")

        def on_press(self):
            frame = RecordsMainFrame.instance
            data = list(PasswordManager.data.items())
            keys = list(PasswordManager.data.keys())
            selected = RecordsMainFrame.instance.focused_button
            if selected is None:
                return
            selected = selected.cget("text")

            dif = -1 if (self.mode == "up") else 1
            index_from = keys.index(selected)
            index_to = index_from + dif
            elem_from = data[index_from]
            elem_to = data[index_to]
            data[index_from] = elem_to
            data[index_to] = elem_from
            PasswordManager.data = dict(data)

            frame.unfocus_record()
            frame.display_records(save_scrolling=True, _filter=frame.last_filter)
            frame.focus_record_by_name(selected)

        def normalize(self):
            frame = RecordsMainFrame.instance
            data = list(PasswordManager.data.keys())
            length = len(data)
            selected = frame.focused_button
            if not selected is None:
                selected = selected.cget("text")
                if (self.mode == "up") and data.index(selected) == 0:
                    self.configure(state="disabled")
                elif (self.mode == "down") and data.index(selected) == length - 1:
                    self.configure(state="disabled")


class SidebarManager(ABC):
    current: "SidebarFrameAbc" = None
    parent = None

    @classmethod
    def init(cls, parent):
        cls.parent = parent

    @classmethod
    def show(cls, sidebar_class, **kwargs):
        if issubclass(sidebar_class, SidebarFrameAbc):
            if cls.current is not None:
                cls.current.reset_lower_sidebar()
                cls.current.destroy()
            cls.current = sidebar_class(cls.parent, width=492, height=346, **kwargs)
            cls.current.grid(row=1, column=1, padx=10, pady=10, sticky="nsew")
        else:
            raise Exception(f"Sidebar class {sidebar_class} not found.")


class SidebarFrameAbc(CTkScrollableFrame, ABC):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)

    @staticmethod
    def reset_lower_sidebar():
        for widget in MainWindow.instance.sidebar_button_frame.winfo_children():
            widget.destroy()


class EmptySidebarFrame(SidebarFrameAbc):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)


class RecordInfoFrame(SidebarFrameAbc):
    def __init__(self, master, record_name, **kwargs):
        super().__init__(master, **kwargs)

        self.frame_buttons = MainWindow.instance.sidebar_button_frame
        self.record_name = record_name

        button_copy = self.CopyButton(master=self.frame_buttons, text="Скопировать", width=140, height=20)
        button_copy.place(in_=self.frame_buttons, relx=0.25, rely=0.5, anchor="center")
        button_edit = tk.CTkButton(master=self.frame_buttons, text="Редактировать", fg_color="#6aab29", hover_color="#548720", width=140, height=20,
                                   command=self.on_edit_button_clicked)
        button_edit.place(in_=self.frame_buttons, relx=0.75, rely=0.5, anchor="center")

        self.display_record_fields()

    def display_record_fields(self):
        record_fields = PasswordManager.data[self.record_name]
        self.grid_columnconfigure(0, weight=0, minsize=20)
        self.grid_columnconfigure(1, weight=1)
        self.grid_columnconfigure(2, weight=0)
        self.grid_columnconfigure(3, weight=0)
        for index, record in enumerate(record_fields.items()):
            record_label = tk.CTkLabel(self, text=record[0] + ":", width=20)
            record_label.grid(row=index, column=0, sticky="ws", pady=(0, 10))

            record_entry = self.RecordHiddableEntry(record[1], master=self)
            record_entry.grid(row=index, column=1, padx=10, sticky="ew")

            record_button_copy = self.RecordCopyButton(record[1], master=self, width=26, text="📋")
            record_button_copy.grid(row=index, column=2, sticky="e")

            record_button_show = self.RecordShowHiddenButton(record_entry, master=self, width=26, text="👁")
            record_button_show.grid(row=index, column=3, padx=(5,6), sticky="e")


    def on_edit_button_clicked(self):
        focused_button = RecordsMainFrame.instance.focused_button
        assert focused_button is not None
        focused_button.on_press()
        SidebarManager.show(RecordEditorFrame, record_name=self.record_name)

    class CopyButton(tk.CTkButton):
        def __init__(self, **kwargs):
            super().__init__(**kwargs)
            self.first_pressed = False
            self.configure(command=self.on_press)

        def on_press(self):
            frame = cast(RecordEditorFrame, SidebarManager.current)
            record = PasswordManager.data[frame.record_name]
            text = "\n".join([f"{k}: {v}" for k, v in record.items()])
            pyperclip.copy(f"\"{frame.record_name}\":\n{text}")
            self.configure(fg_color="#6aab29", hover_color="#548720")
            self.after(500, lambda: self.configure(fg_color="#1f6aa5", hover_color="#144870"))

    class RecordShowHiddenButton(tk.CTkButton):
        def __init__(self, record_entry_widget, **kwargs):
            super().__init__(**kwargs)
            self.record_entry_widget = record_entry_widget
            self.status = "hidden"
            self.configure(command=self.on_press)

        def on_press(self):
            if self.status == "hidden":
                self.status = "shown"
                self.record_entry_widget.show_hidden_field()
                self.configure(fg_color="#6aab29", hover_color="#548720")
            elif self.status == "shown":
                self.status = "hidden"
                self.record_entry_widget.hide_shown_field()
                self.configure(fg_color="#1f6aa5", hover_color="#144870")

    class RecordHiddableEntry(tk.CTkEntry):
        def __init__(self, original_text, **kwargs):
            super().__init__(**kwargs)
            self.text = original_text
            self.hide_shown_field()

        def show_hidden_field(self):
            self.configure(state="normal")
            self.configure(placeholder_text=self.text)
            self.configure(state="disabled")

        def hide_shown_field(self):
            self.configure(state="normal")
            text = "*" * len(self.text)
            self.configure(placeholder_text=text)
            self.configure(state="disabled")

    class RecordCopyButton(tk.CTkButton):
        def __init__(self, original_text, **kwargs):
            super().__init__(**kwargs)
            self.text = original_text
            self.configure(command=self.on_press)

        def on_press(self):
            pyperclip.copy(self.text)
            self.configure(fg_color="#6aab29", hover_color="#548720")
            self.after(500, lambda: self.configure(fg_color="#1f6aa5", hover_color="#144870"))


class RecordEditorFrame(SidebarFrameAbc):
    def __init__(self, master, record_name=None, **kwargs):
        super().__init__(master, **kwargs)

        self.edit_mode = True if record_name else False
        self.record_name = record_name

        self.rows = []
        self.frame_rows_count = 0

        frame_buttons = MainWindow.instance.sidebar_button_frame

        self.button_cancel = tk.CTkButton(frame_buttons, text="Отменить", width=140, height=20, command=self.button_cancel_command)
        self.button_submit = tk.CTkButton(frame_buttons, text="Подтвердить", width=140, height=20, command=self.button_submit_command,
                                          fg_color="#6aab29", hover_color="#548720",
                                          )
        self.button_cancel.place(in_=frame_buttons, relx=0.25, rely=0.5, anchor="center")
        self.button_submit.place(in_=frame_buttons, relx=0.75, rely=0.5, anchor="center")

        record_name_label = tk.CTkLabel(self, text="Имя записи")
        record_name_label.grid(row=0, column=0, padx=(0, 10), pady=(0, 10), sticky="nw")
        self.record_name_entry = tk.CTkEntry(self, placeholder_text="например Банк, Почта", width=300)
        self.record_name_entry.grid(row=0, column=1, padx=(0, 10), pady=(0, 10))
        self.frame_rows_count += 1

        self.frame_manipulator = self.RecordRowsManipulator(master=self)
        self.frame_manipulator.grid(row=1, column=0, columnspan=2)

        self.frame_manipulator.button_add.configure(command=self.add_row)
        self.frame_manipulator.button_remove.configure(command=self.remove_row)

        if not self.edit_mode:
            self.add_row()
            self.add_row("пароль")
        else:
            self.record_name_entry.configure(placeholder_text=record_name)
            self.record_name_entry.configure(state="disabled")
            self.load_rows_to_edit_record()

    def add_row(self, start_name: str = "", start_value: str = ""):
        self.grid_columnconfigure(0, weight=1, minsize=180)
        row_name = tk.CTkEntry(self, placeholder_text="Поле", width=180)
        row_name.grid(row=self.frame_rows_count, column=0, padx=(0, 10), pady=(0, 10), sticky="nw")
        if start_name != "":
            row_name.insert(0, start_name)
        row_value = tk.CTkEntry(self, placeholder_text="Значение", width=300)
        row_value.grid(row=self.frame_rows_count, column=1, padx=(0, 10), pady=(0, 10), sticky="ew")
        if start_value != "":
            row_value.insert(0, start_value)

        row = (row_name, row_value)
        self.rows.append(row)

        self.frame_rows_count += 1
        self.move_manipulator()

    def remove_row(self):
        last_row = self.rows[-1]
        last_row_name_entry: tk.CTkEntry = last_row[0]
        last_row_value_entry: tk.CTkEntry = last_row[1]
        last_row_name_entry.destroy()
        last_row_value_entry.destroy()

        del self.rows[-1]
        self.frame_rows_count -= 1
        self.move_manipulator()

    def button_cancel_command(self):
        if self.edit_mode:
            RecordsMainFrame.instance.focus_record_by_name(self.record_name)
            SidebarManager.show(RecordInfoFrame, record_name=self.record_name)
        else:
            SidebarManager.show(EmptySidebarFrame)

    def button_submit_command(self):
        name: str = self.record_name_entry.get()
        value = {}
        if not self.edit_mode:
            if name.strip() == "":
                showwarning("Мало данных", "Напиши заголовок для твоей записи пароля!")
                return
            if name.strip().lower() in [i.strip().lower() for i in PasswordManager.data]:
                showwarning("Ошибка", f"Запись с именем {name} уже есть")
                return
        else:
            name = self.record_name
        for row in self.rows:
            row_name, row_value = [i.get() for i in row]
            if row_name.strip() == "":
                continue
            elif row_value.strip() == "":
                continue
            else:
                value[row_name] = row_value
        if len(value) == 0:
            showwarning("Мало данных", "Напиши хотя-бы одно поле для твоей записи!")
            return
        PasswordManager.data[name] = value

        main_frame = RecordsMainFrame.instance
        main_frame.display_records(save_scrolling=True, _filter=main_frame.last_filter)
        RecordsMainFrame.instance.focus_record_by_name(name)
        SidebarManager.show(RecordInfoFrame, record_name=name)

    def move_manipulator(self):
        self.frame_manipulator.destroy()

        self.frame_manipulator = self.RecordRowsManipulator(master=self)
        self.frame_manipulator.grid(row=self.frame_rows_count + 1, column=0, columnspan=2)

        self.frame_manipulator.button_add.configure(command=self.add_row)
        self.frame_manipulator.button_remove.configure(command=self.remove_row)

        if self.frame_rows_count == 1:
            self.frame_manipulator.button_remove.configure(state="disabled")
            self.button_submit.configure(state="disabled")
        else:
            self.button_submit.configure(state="normal")

    def load_rows_to_edit_record(self):
        assert not self.record_name is None
        rows = PasswordManager.data[self.record_name]
        for row in rows.items():
            self.add_row(row[0], row[1])

    class RecordRowsManipulator(tk.CTkFrame):
        def __init__(self, master):
            super().__init__(master)
            self.master = master

            self.button_add = tk.CTkButton(self, text="+", width=10)
            self.button_add.grid(row=0, column=0)
            self.button_remove = tk.CTkButton(self, text="-", width=10)
            self.button_remove.grid(row=0, column=1)


if __name__ == "__main__":
    app = MainWindow()

    login = LoginWindow(app)
    app.wait_window(login)

    if PasswordManager.passed:
        app.records_frame.display_records()
        app.mainloop()
        # PasswordManager.save()
