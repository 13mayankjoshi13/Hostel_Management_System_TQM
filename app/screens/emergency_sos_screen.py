"""Student SOS submission and Warden/Security response queue."""
import tkinter as tk
from tkinter import ttk, messagebox
from app.services import safety_service
from app.utils import session
from app.utils.validation import ValidationError
from app.utils.exception_handler import handle_unexpected_error
from app.theme import COLORS, build_panel, build_table, form_card, form_row, section_header

class EmergencySOSScreen(tk.Frame):
    def __init__(self,parent,fonts):
        super().__init__(parent,bg=COLORS['background']); self.fonts=fonts
        role=session.get_role(); self.student=role=='Student'
        section_header(self,'Emergency SOS','Raise an urgent alert or manage active emergency responses.',fonts)
        if self.student:
            card=form_card(self,'Send emergency alert',fonts); self.kind=tk.StringVar(value='Medical'); self.details=tk.StringVar()
            form_row(card,fonts,0,'Emergency type',ttk.Combobox(card,textvariable=self.kind,values=safety_service.TYPES,state='readonly'))
            form_row(card,fonts,1,'Details (optional)',ttk.Entry(card,textvariable=self.details))
            ttk.Button(card,text='SEND SOS NOW',style='Primary.TButton',command=self.send).grid(row=2,column=1,sticky='w',pady=10)
            history=build_panel(self,'My emergency alerts',fonts)
            self.tree=build_table(history,('id','type','status','created','note'),('ID','Type','Status','Raised','Response'),(45,110,110,150,220),height=7); self.tree.pack(fill='both',expand=True)
        else:
            panel=build_panel(self,'Active emergency alerts',fonts)
            self.tree=build_table(panel,('id','student','reg','room','type','details','status','created'),('ID','Student','Reg. no.','Room','Type','Details','Status','Raised'),(45,120,100,60,100,170,100,130),height=12); self.tree.pack(fill='both',expand=True)
            bar=tk.Frame(panel,bg=COLORS['surface']); bar.pack(fill='x',pady=8)
            self.status=tk.StringVar(value='Acknowledged'); self.note=tk.StringVar()
            ttk.Combobox(bar,textvariable=self.status,values=('Acknowledged','Responding','Resolved'),state='readonly',width=15).pack(side='left')
            ttk.Entry(bar,textvariable=self.note,width=35).pack(side='left',padx=6)
            ttk.Button(bar,text='Update selected',style='Primary.TButton',command=self.update).pack(side='left')
        self.refresh()
    def send(self):
        try:
            ident=safety_service.raise_sos(self.kind.get(),self.details.get()); self.details.set(''); messagebox.showinfo('Emergency SOS',f'Alert #{ident} sent. Contact hostel security directly if immediate help is needed.')
            self.refresh()
        except ValidationError as e: messagebox.showerror('Emergency SOS',str(e))
        except Exception as e: handle_unexpected_error('Emergency SOS','sos_send',e)
    def update(self):
        sel=self.tree.selection()
        if not sel: messagebox.showerror('Emergency SOS','Select an alert.'); return
        try: safety_service.update_sos(self.tree.item(sel[0])['values'][0],self.status.get(),self.note.get()); self.note.set(''); self.refresh()
        except ValidationError as e: messagebox.showerror('Emergency SOS',str(e))
        except Exception as e: handle_unexpected_error('Emergency SOS','sos_update',e)
    def refresh(self):
        for x in self.tree.get_children(): self.tree.delete(x)
        if self.student:
            for r in safety_service.my_sos(): self.tree.insert('','end',values=(r['sos_id'],r['kind'],r['status'],r['created_at'],r['response_note']))
            return
        for r in safety_service.list_sos(): self.tree.insert('','end',values=tuple(r[k] for k in ('sos_id','student_name','registration_number','room_number','kind','details','status','created_at')))
