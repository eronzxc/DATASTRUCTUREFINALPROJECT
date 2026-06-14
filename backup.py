import matplotlib
matplotlib.use('TkAgg')  # VSCode fix
import pandas as pd
import matplotlib.pyplot as plt
import requests
from io import StringIO
import tkinter as tk
from tkinter import messagebox
import threading
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class NYCCollisionsGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🏎️ NYC Collisions 2024 - CLICK BUTTONS!")
        self.root.geometry("1100x700")
        self.root.configure(bg='#34495e')
        self.df = None
        self.setup_ui()
    
    def setup_ui(self):
        # Title
        title = tk.Label(self.root, text="🏎️  NYC MOTOR COLLISIONS 2024 ANALYZER", 
                        font=('Arial', 28, 'bold'), bg='#34495e', fg='white')
        title.pack(pady=20)
        
        # Status
        self.status_var = tk.StringVar(value="👆 CLICK 'LOAD DATA'")
        self.status_label = tk.Label(self.root, textvariable=self.status_var,
                                   font=('Arial', 16, 'bold'), bg='#34495e', fg='#f1c40f')
        self.status_label.pack(pady=10)
        
        # Load button
        self.load_btn = tk.Button(self.root, text="📥 LOAD 2024 DATA (2 mins)", 
                                command=self.start_load, bg='#27ae60', fg='white',
                                font=('Arial', 18, 'bold'), padx=50, pady=20)
        self.load_btn.pack(pady=30)
        
        # Buttons frame (initially disabled)
        self.button_frame = tk.Frame(self.root, bg='#34495e')
        self.button_frame.pack(pady=30)
        
        self.buttons = {}
        btn_configs = [
            ("🚗 VEHICLES", self.show_vehicles, '#e74c3c'),
            ("🏙️ BOROUGHS", self.show_boroughs, '#3498db'),
            ("🛣️ STREETS", self.show_streets, '#f39c12'),
            ("📅 TOP 5 MONTHS", self.show_top5_months, '#9b59b6'),
            ("📅 ALL MONTHS DETAIL", self.show_all_months, '#8e44ad'),
            ("💥 SUMMARY", self.show_summary, '#e67e22')
        ]
        
        for i, (text, cmd, color) in enumerate(btn_configs):
            btn = tk.Button(self.button_frame, text=text, command=cmd,
                          bg=color, fg='white', font=('Arial', 16, 'bold'),
                          padx=30, pady=20, state='disabled')
            btn.grid(row=i//3, column=i%3, padx=15, pady=15, ipadx=20, ipady=10)
            self.buttons[text] = btn
    
    def start_load(self):
        self.load_btn.config(state='disabled')
        thread = threading.Thread(target=self.load_data, daemon=True)
        thread.start()
    
    def load_data(self):
        """Load data safely from thread"""
        try:
            self.root.after(0, lambda: self.status_var.set("🔄 Downloading..."))
            
            base_url = "https://data.cityofnewyork.us/resource/h9gi-nx95.csv"
            params = {"$where": "crash_date between '2024-01-01T00:00:00' and '2024-12-31T23:59:59'", "$limit": 5000000}
            response = requests.get(base_url, params=params)
            response.raise_for_status()
            
            self.df = pd.read_csv(StringIO(response.text))
            
            # Quick process
            for col in ["number_of_persons_injured", "number_of_persons_killed"]:
                if col in self.df.columns:
                    self.df[col] = self.df[col].fillna(0).astype(int)
            
            ti, tk = self.total_killed_injured()
            self.root.after(0, lambda: self.status_var.set(
                f"✅ LOADED! {len(self.df):,} crashes | Injured: {ti:,} | Killed: {tk:,}"
            ))
            self.root.after(0, self.enable_buttons)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            self.root.after(0, lambda: self.status_var.set("❌ Failed - retry"))
            self.root.after(0, lambda: self.load_btn.config(state='normal'))
    
    def total_killed_injured(self):
        if self.df is None: return 0, 0
        return int(self.df["number_of_persons_injured"].sum()), int(self.df["number_of_persons_killed"].sum())
    
    def top5_vehicles(self):
        if self.df is None or "vehicle_type_code1" not in self.df.columns: return pd.Series()
        return self.df["vehicle_type_code1"].value_counts().head(5)
    
    def top5_borough(self):
        if self.df is None or "borough" not in self.df.columns: return pd.Series()
        s = self.df.groupby("borough")["number_of_persons_injured"].sum() + self.df.groupby("borough")["number_of_persons_killed"].sum()
        return s.sort_values(ascending=False).head(5)
    
    def top5_street(self):
        if self.df is None or "on_street_name" not in self.df.columns: return pd.Series()
        s = self.df.groupby("on_street_name")["number_of_persons_injured"].sum() + self.df.groupby("on_street_name")["number_of_persons_killed"].sum()
        return s.dropna().sort_values(ascending=False).head(5)
    
    def enable_buttons(self):
        for btn in self.buttons.values():
            btn.config(state='normal')
        self.load_btn.config(state='normal')
    
    def show_graph(self, series, title):
        if series.empty:
            messagebox.showwarning("No Data", "No data for this chart!")
            return
        
        # New window
        win = tk.Toplevel(self.root)
        win.title(title[:50] + "...")
        win.geometry("1000x650")
        
        fig, ax = plt.subplots(figsize=(12, 7))
        colors = plt.cm.Set2(range(len(series)))
        bars = ax.bar(range(len(series)), series.values, color=colors, alpha=0.85, linewidth=2)
        
        for i, (bar, val) in enumerate(zip(bars, series.values)):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + max(series.values)*0.01,
                   f'{int(val):,}', ha='center', va='bottom', fontweight='bold', fontsize=11)
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax.set_xticks(range(len(series)))
        ax.set_xticklabels(series.index.astype(str), rotation=45, ha='right')
        ax.grid(True, alpha=0.3)
        
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        tk.Button(win, text="❌ CLOSE", command=win.destroy, bg='red', fg='white',
                 font=('Arial', 14, 'bold')).pack(pady=10)
    
    def show_dual_graph(self, series1, series2, labels, title):
        if series1.empty or series2.empty:
            messagebox.showwarning("No Data", "No data for this chart!")
            return
        
        # New window
        win = tk.Toplevel(self.root)
        win.title(title[:50] + "...")
        win.geometry("1000x650")
        
        fig, ax = plt.subplots(figsize=(12, 7))
        x = range(len(labels))
        width = 0.35
        bars1 = ax.bar([i - width/2 for i in x], series1.values, width, label='Injured', color='skyblue', alpha=0.85)
        bars2 = ax.bar([i + width/2 for i in x], series2.values, width, label='Killed', color='salmon', alpha=0.85)
        
        # Add text labels
        max_val = max(series1.values.max(), series2.values.max())
        for bar in bars1:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, height + max_val*0.01,
                   f'{int(height):,}', ha='center', va='bottom', fontweight='bold', fontsize=9)
        for bar in bars2:
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, height + max_val*0.01,
                   f'{int(height):,}', ha='center', va='bottom', fontweight='bold', fontsize=9)
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=45, ha='right')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        canvas = FigureCanvasTkAgg(fig, master=win)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        tk.Button(win, text="❌ CLOSE", command=win.destroy, bg='red', fg='white',
                 font=('Arial', 14, 'bold')).pack(pady=10)
    
    def show_vehicles(self): self.show_graph(self.top5_vehicles(), "🚗 TOP 5 VEHICLES (Vehicle 1)")
    def show_boroughs(self): self.show_graph(self.top5_borough(), "🏙️ TOP 5 BOROUGHS")
    def show_streets(self): self.show_graph(self.top5_street(), "🛣️ TOP 5 STREETS")
    
    def show_top5_months(self):
        if self.df is None: return
        self.df["crash_month"] = pd.to_datetime(self.df["crash_date"], errors='coerce').dt.month
        totals = self.df.groupby("crash_month")["number_of_persons_injured"].sum() + self.df.groupby("crash_month")["number_of_persons_killed"].sum()
        top5 = totals.sort_values(ascending=False).head(5)
        injured = self.df[self.df["crash_month"].isin(top5.index)].groupby("crash_month")["number_of_persons_injured"].sum().reindex(top5.index)
        killed = self.df[self.df["crash_month"].isin(top5.index)].groupby("crash_month")["number_of_persons_killed"].sum().reindex(top5.index)
        labels = [f"Month {int(x)}" for x in top5.index]
        self.show_dual_graph(injured, killed, labels, "📅 TOP 5 MONTHS")
    
    def show_all_months(self):
        if self.df is None: return
        self.df["crash_month"] = pd.to_datetime(self.df["crash_date"], errors='coerce').dt.month
        injured = self.df.groupby("crash_month")["number_of_persons_injured"].sum().reindex(range(1,13), fill_value=0)
        killed = self.df.groupby("crash_month")["number_of_persons_killed"].sum().reindex(range(1,13), fill_value=0)
        labels = [f"Month {x}" for x in range(1,13)]
        self.show_dual_graph(injured, killed, labels, "📅 ALL MONTHS DETAIL")
    
    def show_summary(self):
        ti, tk = self.total_killed_injured()
        s = pd.Series({"Injured": ti, "Killed": tk})
        self.show_graph(s, "💥 TOTAL INJURED vs KILLED")

if __name__ == "__main__":
    root = tk.Tk()
    app = NYCCollisionsGUI(root)
    root.mainloop()