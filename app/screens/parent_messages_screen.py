"""Parent-Warden private message thread."""
import tkinter as tk
from tkinter import ttk, messagebox
from app.services import parent_message_service
from app.utils import session
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, section_header

class ParentMessagesScreen(tk.Frame):
    def __init__(self,parent,fonts):
        super().__init__(parent,bg=COLORS['background']); self.fonts=fonts; self.is_parent=session.get_role()=='Parent'; self.student_id=None
        section_header(self,'Parent–Warden Messages','Private communication linked to one student record.',fonts)
        if not self.is_parent:
            p=build_panel(self,'Parent conversations',fonts); self.threads=build_table(p,('sid','student','last'),('Student ID','Student','Last message'),(90,220,180),height=5); self.threads.pack(fill='x'); self.threads.bind('<<TreeviewSelect>>',self.choose)
        self.panel=build_panel(self,'Conversation',fonts); self.log=tk.Text(self.panel,height=14,wrap='word',state='disabled',bg=COLORS['surface'],fg=COLORS['text_primary'],relief='flat'); self.log.pack(fill='both',expand=True,pady=(0,8))
        bar=tk.Frame(self.panel,bg=COLORS['surface']); bar.pack(fill='x'); self.message=tk.StringVar(); ttk.Entry(bar,textvariable=self.message).pack(side='left',fill='x',expand=True); ttk.Button(bar,text='Send',style='Primary.TButton',command=self.send).pack(side='left',padx=6)
        self.refresh()
    def choose(self,event=None):
        sel=self.threads.selection()
        if sel: self.student_id=self.threads.item(sel[0])['values'][0]; self.refresh_messages()
    def refresh(self):
        if not self.is_parent:
            for x in self.threads.get_children(): self.threads.delete(x)
            for r in parent_message_service.conversations(): self.threads.insert('','end',values=(r['student_id'],r['name'],r['last_message']))
            if self.student_id: self.refresh_messages()
        else: self.refresh_messages()
    def refresh_messages(self):
        try: rows=parent_message_service.messages(self.student_id)
        except ValidationError as e: messagebox.showerror('Messages',str(e)); return
        self.log.configure(state='normal'); self.log.delete('1.0','end')
        for r in rows: self.log.insert('end',f"{r['created_at']}  |  {r['sender_role']} ({r['sender_name']})\n{r['body']}\n\n")
        self.log.configure(state='disabled'); self.log.see('end')
    def send(self):
        try:
            parent_message_service.send_message(self.message.get(),self.student_id); self.message.set(''); self.refresh()
        except ValidationError as e: messagebox.showerror('Messages',str(e))
        except Exception as e: handle_unexpected_error('Messages','parent_message_send',e)
