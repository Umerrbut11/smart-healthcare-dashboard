# smart_health_dashboard_final.py
import warnings
warnings.simplefilter(action='ignore', category=FutureWarning)
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import pandas as pd
import numpy as np
from datetime import datetime, time as datetime_time
from tkcalendar import DateEntry
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import cross_val_score
import joblib
import sqlite3
import mplcursors
import threading
import winsound
import os
import logging
# ---------------------------
# Logging Setup
# ---------------------------
logging.basicConfig(level=logging.INFO, filename="app.log", filemode="a",
                    format="%(asctime)s - %(levelname)s - %(message)s")
# ---------------------------
# Constants
# ---------------------------
DB_FILE = "health_data.db"
BMI_MODEL_FILE = "bmi_model.pkl"
RISK_MODEL_FILE = "risk_model.pkl"
METRIC_COLORS = {
    "Food": "#1f77b4",
    "Exercise": "#ff7f0e",
    "Water": "#2ca02c",
    "Sleep": "#d62728",
    "BMI": "#9467bd",
    "Risk": "#8c564b"
}

# ---------------------------
# Database helpers
# ---------------------------
def ensure_db():
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS health (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    Date TEXT NOT NULL,
                    Food REAL NOT NULL,
                    Exercise REAL NOT NULL,
                    Water REAL NOT NULL,
                    Sleep REAL NOT NULL,
                    Weight REAL NOT NULL,
                    Height REAL NOT NULL,
                    BMI REAL NOT NULL
                );
            """)
            conn.commit()
    except Exception as e:
        logging.error(f"Database setup error: {e}")

def read_all_data() -> pd.DataFrame:
    ensure_db()
    try:
        with sqlite3.connect(DB_FILE) as conn:
            df = pd.read_sql("SELECT * FROM health", conn, parse_dates=["Date"])
    except Exception:
        df = pd.DataFrame(columns=["Date","Food","Exercise","Water","Sleep","Weight","Height","BMI"])
    if not df.empty:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date").reset_index(drop=True)
    return df

def insert_row(row: dict):
    ensure_db()
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO health (Date, Food, Exercise, Water, Sleep, Weight, Height, BMI)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """, (
                row["Date"], float(row["Food"]), float(row["Exercise"]), float(row["Water"]),
                float(row["Sleep"]), float(row["Weight"]), float(row["Height"]), float(row["BMI"])
            ))
            conn.commit()
    except Exception as e:
        logging.error(f"Error inserting row: {e}")
        # database clear function
def clear_database():
    """Delete all rows from the health table."""
    ensure_db()
    try:
        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM health;")
            conn.commit()
        logging.info("Database cleared successfully.")
    except Exception as e:
        logging.error(f"Failed to clear database: {e}")

# ---------------------------
# ML helpers
# ---------------------------
def train_bmi_model(df):
    if len(df) < 5:
        return None
    X = df[["Food","Exercise","Water","Sleep","Weight","Height"]].values
    y = df["BMI"].values
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)
    scores = cross_val_score(model, X, y, cv=min(5,len(df)))
    logging.info(f"BMI model trained with CV mean score: {scores.mean():.2f}")
    joblib.dump(model, BMI_MODEL_FILE)
    return model

def train_risk_model(df):
    if len(df) < 5:
        return None
    def compute_risk(row):
        score = 0
        if row["Food"]>2500: score+=2
        if row["Exercise"]<30: score+=2
        if row["Water"]<2000: score+=1
        if row["Sleep"]<6 or row["Sleep"]>9: score+=1
        if row["BMI"]>=30: score+=3
        if score<=2: return 0
        elif score<=5: return 1
        else: return 2
    df["RiskLabel"] = df.apply(compute_risk, axis=1)
    X = df[["Food","Exercise","Water","Sleep","Weight","Height"]].values
    y = df["RiskLabel"].values
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)
    joblib.dump(model, RISK_MODEL_FILE)
    return model

def load_or_train_models(df):
    bmi_model, risk_model = None, None
    if os.path.exists(BMI_MODEL_FILE):
        try: bmi_model = joblib.load(BMI_MODEL_FILE)
        except Exception as e: logging.warning(f"BMI model load failed: {e}")
    if os.path.exists(RISK_MODEL_FILE):
        try: risk_model = joblib.load(RISK_MODEL_FILE)
        except Exception as e: logging.warning(f"Risk model load failed: {e}")
    if not bmi_model: bmi_model = train_bmi_model(df)
    if not risk_model: risk_model = train_risk_model(df)
    return bmi_model, risk_model
  # Theme
    # ---------------------------
    def set_theme(self):
        bg, fg = ("#222","#eee") if self.dark_mode.get() else ("#f4f6fb","#222")
        self.root.configure(bg=bg)
        self.style.configure(".", background=bg, foreground=fg)

    def toggle_dark_mode(self):
        self.set_theme()
        self.refresh_charts()

    # ---------------------------
# dashboard class

from tkcalendar import DateEntry
import tkinter as tk
from tkinter import ttk
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class SmartHealthDashboard:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Health Dashboard")
        self.root.geometry("1350x850")
        self.dark_mode = tk.BooleanVar(value=False)
        self.style = ttk.Style(root)
        # self.set_theme()  
        # def set_theme(self)
# Analysis display area
        tk.Label(self.root, text="Analysis:").pack(pady=(10,0))
        self.analysis_text = tk.Text(self.root, height=5, width=80)
        self.analysis_text.pack(pady=(0,10))
        self.reminder_enabled = tk.BooleanVar(value=True)  # Default: enabled
        self.reminder_checkbox = tk.Checkbutton(self.root, text="Enable Reminders",
                                        variable=self.reminder_enabled)
        self.reminder_checkbox.pack(pady=(5,10))


        # Load data and models
        self.df = read_all_data()  # Your function to load data
        self.metrics = ["Food", "Exercise", "Water", "Sleep", "BMI"]
        self.bmi_model, self.risk_model = load_or_train_models(self.df)

        # ------------------------
        # Date Range Widgets
        # ------------------------
        tk.Label(self.root, text="Start Date:").pack()
        self.start_date_entry = DateEntry(self.root, width=12, background='darkblue',
                                          foreground='white', borderwidth=2)
        self.start_date_entry.pack()

        tk.Label(self.root, text="End Date:").pack()
        self.end_date_entry = DateEntry(self.root, width=12, background='darkblue',
                                        foreground='white', borderwidth=2)
        self.end_date_entry.pack()

        filter_button = tk.Button(self.root, text="Apply Filter", command=self.update_charts)
        filter_button.pack()

        # Optional: auto-update charts on date change
        self.start_date_entry.bind("<<DateEntrySelected>>", lambda e: self.update_charts())
        self.end_date_entry.bind("<<DateEntrySelected>>", lambda e: self.update_charts())
        # ------------------------

        # Create tabs and charts
        self.create_tabs()
        self.refresh_charts()
        self.predict_latest()  # Your existing method

        # Start reminder loop
        self.reminder_job = None
        self.run_reminder_loop()  # Your existing method

    # ------------------------
    # Tabs and Chart Setup
    # ------------------------
    def create_tabs(self):
        self.tab_control = ttk.Notebook(self.root)
        self.tab_control.pack(expand=1, fill="both")

        # Food Tab
        self.tab1 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab1, text="Food")
        fig, self.ax_food = plt.subplots(figsize=(6,4))
        self.canvas_food = FigureCanvasTkAgg(fig, self.tab1)
        self.canvas_food.get_tk_widget().pack(fill='both', expand=True)

        # Exercise Tab
        self.tab2 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab2, text="Exercise")
        fig, self.ax_exercise = plt.subplots(figsize=(6,4))
        self.canvas_exercise = FigureCanvasTkAgg(fig, self.tab2)
        self.canvas_exercise.get_tk_widget().pack(fill='both', expand=True)

        # Water Tab
        self.tab3 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab3, text="Water")
        fig, self.ax_water = plt.subplots(figsize=(6,4))
        self.canvas_water = FigureCanvasTkAgg(fig, self.tab3)
        self.canvas_water.get_tk_widget().pack(fill='both', expand=True)

        # Sleep Tab
        self.tab4 = ttk.Frame(self.tab_control)
        self.tab_control.add(self.tab4, text="Sleep")
        fig, self.ax_sleep = plt.subplots(figsize=(6,4))
        self.canvas_sleep = FigureCanvasTkAgg(fig, self.tab4)
        self.canvas_sleep.get_tk_widget().pack(fill='both', expand=True)

    # ------------------------
    # Refresh charts initially
    # ------------------------
    def refresh_charts(self):
        data_to_plot = self.df.copy()  # Full data initially
        self.plot_chart_food(data_to_plot)
        self.plot_chart_exercise(data_to_plot)
        self.plot_chart_water(data_to_plot)
        self.plot_chart_sleep(data_to_plot)

    # ------------------------
    # Update charts with filtered data
    # ------------------------
    def update_charts(self):
        start_date = self.start_date_entry.get_date()
        end_date = self.end_date_entry.get_date()

        filtered_df = self.df[(self.df['DATE'] >= pd.Timestamp(start_date)) &
                              (self.df['date'] <= pd.Timestamp(end_date))]

        self.plot_chart_food(filtered_df)
        self.plot_chart_exercise(filtered_df)
        self.plot_chart_water(filtered_df)
        self.plot_chart_sleep(filtered_df)

    # ------------------------
    # Plotting functions
    # ------------------------
    def plot_chart_food(self, data):
        self.ax_food.clear()
        self.ax_food.plot(data['date'], data['Food'])
        self.canvas_food.draw()

    def plot_chart_exercise(self, data):
        self.ax_exercise.clear()
        self.ax_exercise.plot(data['date'], data['Exercise'])
        self.canvas_exercise.draw()

    def plot_chart_water(self, data):
        self.ax_water.clear()
        self.ax_water.plot(data['date'], data['Water'])
        self.canvas_water.draw()

    def plot_chart_sleep(self, data):
        self.ax_sleep.clear()
        self.ax_sleep.plot(data['date'], data['Sleep'])
        self.canvas_sleep.draw()

    # ---------------------------
     # Database Viewer Tab
    # ---------------------------
    def create_database_tab(self):
        frame = ttk.Frame(self.tab_database)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        # Table
        self.db_tree = ttk.Treeview(frame, columns=("Date","Food","Exercise","Water","Sleep","Weight","Height","BMI"),
                                    show="headings", height=20)
        self.db_tree.pack(fill="both", expand=True)

        for col in ("Date","Food","Exercise","Water","Sleep","Weight","Height","BMI"):
            self.db_tree.heading(col, text=col)
            self.db_tree.column(col, width=120)

        # Buttons Frame
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)

        ttk.Button(btn_frame, text="Refresh", command=self.load_database_table).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_selected_row).grid(row=0, column=1, padx=8)
        ttk.Button(btn_frame, text="Open DB File", command=self.open_db_file).grid(row=0, column=2, padx=8)
       

        self.load_database_table()

    def load_database_table(self):
        # Clear old data
        for row in self.db_tree.get_children():
            self.db_tree.delete(row)

        df = read_all_data()
        if df.empty:
            return

        for _, row in df.iterrows():
            self.db_tree.insert("", "end", values=(
                row["Date"].strftime("%Y-%m-%d"),
                row["Food"],
                row["Exercise"],
                row["Water"],
                row["Sleep"],
                row["Weight"],
                row["Height"],
                row["BMI"]
            ))

    def delete_selected_row(self):
        selected = self.db_tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Select a row first.")
            return

        row_values = self.db_tree.item(selected)["values"]
        date_value = row_values[0]

        with sqlite3.connect(DB_FILE) as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM health WHERE Date = ?", (date_value,))
            conn.commit()

        self.load_database_table()
        messagebox.showinfo("Deleted", "Row deleted successfully.")
        
       
    def open_db_file(self):
        try:
            os.startfile(DB_FILE)  # Windows
        except:
            os.system(f"explorer .")
            
    # Input Tab
    # ---------------------------
    def create_input_tab(self):
        frame = ttk.LabelFrame(self.tab_input, text="Log Daily Health Metrics", padding=15)
        frame.pack(padx=20, pady=20, fill="x")

        labels = [("Date (YYYY-MM-DD)","Date"), ("Food Calories","Food"), ("Exercise Minutes","Exercise"),
                  ("Water Intake (ml)","Water"), ("Sleep Hours","Sleep"), ("Weight (kg)","Weight"), ("Height (cm)","Height")]
        self.entries = {}
        defaults = {"Date": datetime.today().strftime("%Y-%m-%d"), "Food":"","Exercise":"","Water":"","Sleep":"","Weight":"70","Height":"170"}

        for r, (lbl, key) in enumerate(labels):
            ttk.Label(frame, text=lbl).grid(row=r, column=0, sticky="w", padx=6, pady=6)
            ent = ttk.Entry(frame, width=20)
            ent.grid(row=r, column=1, padx=6, pady=6)
            ent.insert(0, defaults[key])
            self.entries[key] = ent
# buttons
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=len(labels), column=0, columnspan=2, pady=10)
        ttk.Button(btn_frame, text="Submit Entry", command=self.on_submit).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Import File", command=self.import_data).pack(side="left", padx=5)
        ttk.Checkbutton(btn_frame, text="Dark Mode", variable=self.dark_mode, command=self.toggle_dark_mode).pack(side="left", padx=5)

    # ---------------------------
    # Dashboard Tab
    # ---------------------------
    def create_dashboard_tab(self):
        frame = ttk.LabelFrame(self.tab_dashboard, text="Dashboard Charts", padding=6)
        frame.pack(side="top", fill="both", expand=True, padx=8, pady=8)
        self.fig, axs_temp = plt.subplots(2,2, figsize=(12,8))
        self.axs = axs_temp.flatten()
        self.canvas = FigureCanvasTkAgg(self.fig, master=frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

        selector_frame = ttk.Frame(self.tab_dashboard)
        selector_frame.pack(pady=5)
        ttk.Label(selector_frame, text="Select metrics to display:").pack(side="left")
        self.metric_vars = {}
        for metric in self.metrics:
            var = tk.BooleanVar(value=True)
            chk = ttk.Checkbutton(selector_frame, text=metric, variable=var, command=self.refresh_charts)
            chk.pack(side="left", padx=2)
            self.metric_vars[metric] = var

    # ---------------------------
    # Analysis Tab
    # ---------------------------
    def create_analysis_tab(self):
        frame = ttk.LabelFrame(self.tab_analysis, text="Analysis / Predictions", padding=6)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.analysis_text = tk.Text(frame, height=25)
        self.analysis_text.pack(fill="both", expand=True)

    # ---------------------------
    # Advice Tab
    # ---------------------------
    def create_advice_tab(self):
        frame = ttk.LabelFrame(self.tab_advice, text="Actionable Health Advice", padding=10)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        self.advice_text = tk.Text(frame, height=25)
        self.advice_text.pack(fill="both", expand=True)

    def update_advice_tab(self):
        self.advice_text.delete("1.0", tk.END)
        if self.df.empty:
            self.advice_text.insert(tk.END, "No data available for advice.\n")
            return
        latest = self.df.sort_values("Date").iloc[-1]
        advice_lines = []
        # BMI-based advice
        bmi = latest["BMI"]
        if bmi < 18.5:
            advice_lines.append(f"BMI {bmi:.1f} is low. Increase healthy caloric intake by ~300 kcal/day.")
        elif bmi < 25:
            advice_lines.append(f"BMI {bmi:.1f} is normal. Maintain balanced diet and activity.")
        elif bmi < 30:
            advice_lines.append(f"BMI {bmi:.1f} is overweight. Reduce calories by ~250 kcal/day and increase exercise by 20 min/day.")
        else:
            advice_lines.append(f"BMI {bmi:.1f} is high. Consider strict diet and +30 min/day exercise; consult a doctor.")
        # Metric trends with actionable advice
        for metric in ["Food","Exercise","Water","Sleep"]:
            trend, amount = self.compute_actionable_trend(metric)
            if trend=="Increase":
                advice_lines.append(f"{metric}: trend decreasing. Aim to increase by {amount:.0f} units per day.")
            elif trend=="Decrease":
                advice_lines.append(f"{metric}: trend increasing. Aim to decrease by {amount:.0f} units per day.")
           # Risk advice
        risk_label = self.predict_risk(latest)
        if risk_label=="High":
            advice_lines.append("Overall health risk HIGH. Immediate lifestyle adjustments recommended.")
        elif risk_label=="Moderate":
            advice_lines.append("Overall health risk moderate. Keep monitoring and improve weak metrics.")
        else:
            advice_lines.append("Overall health risk low. Maintain your healthy habits.")

        for line in advice_lines:
            self.advice_text.insert(tk.END, f"- {line}\n")

    def compute_actionable_trend(self, metric):
        series = self.df[metric]
        if len(series)<3: return "Stable", 0
        delta = series.iloc[-1]-series.iloc[-2]
        if delta<0: return "Increase", abs(delta)
        elif delta>0: return "Decrease", abs(delta)
        else: return "Stable",0
    
    # Reminder Tab
    # ---------------------------
    def create_reminder_tab(self):
        frame = ttk.LabelFrame(self.tab_reminder, text="Daily Reminder", padding=10)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        ttk.Label(frame, text="Time (HH:MM, 24h):").grid(row=0, column=0, sticky="w")
        self.reminder_entry = ttk.Entry(frame, width=10)
        self.reminder_entry.grid(row=0, column=1, sticky="w", pady=4)
        self.reminder_entry.insert(0,"09:00")
        self.reminder_enabled = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="Enable Reminder", variable=self.reminder_enabled).grid(row=1, column=0, columnspan=2, sticky="w", pady=4)
        self.sound_enabled = tk.BooleanVar(value=True)
        ttk.Checkbutton(frame, text="Enable Sound", variable=self.sound_enabled).grid(row=2, column=1, sticky="w")

    # ---------------------------
    # Database Tab
    # ---------------------------
    def create_database_tab(self):
        frame = ttk.Frame(self.tab_database)
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        self.db_tree = ttk.Treeview(frame, columns=("Date","Food","Exercise","Water","Sleep","Weight","Height","BMI"), show="headings", height=20)
        self.db_tree.pack(fill="both", expand=True)

        for col in ("Date","Food","Exercise","Water","Sleep","Weight","Height","BMI"):
            self.db_tree.heading(col, text=col)
            self.db_tree.column(col, width=120)

        btn_frame = ttk.Frame(frame)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Refresh", command=self.load_database_table).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Delete Selected", command=self.delete_selected_row).grid(row=0, column=1, padx=8)
        ttk.Button(btn_frame, text="Open DB File", command=self.open_db_file).grid(row=0, column=2, padx=8)
        self.load_database_table()

    # ---------------------------
    # Submit Entry
    # ---------------------------
    def on_submit(self):
        data = self.validate_inputs()
        if not data: return
        insert_row(data)
        self.df = read_all_data()
        self.bmi_model, self.risk_model = load_or_train_models(self.df)
        self.refresh_charts()
        self.predict_latest()
        self.update_advice_tab()
        messagebox.showinfo("Saved", "Entry saved successfully!")

    # ---------------------------
    # Validate Inputs
    # ---------------------------
    def validate_inputs(self):
        data = {}
        try:
            data["Date"] = datetime.strptime(self.entries["Date"].get(), "%Y-%m-%d").strftime("%Y-%m-%d")
        except Exception:
            messagebox.showerror("Invalid input", "Date must be YYYY-MM-DD")
            return None
        try:
            for key in ["Food","Exercise","Water","Sleep","Weight","Height"]:
                val = self.entries[key].get().strip()
                if not val: val = 0
                data[key] = float(val)
            if data["Height"] <= 0: raise ValueError
        except Exception:
            messagebox.showerror("Invalid input", "Numeric fields must be valid and Height>0")
            return None
        data["BMI"] = round(data["Weight"]/((data["Height"]/100)**2),2)
        return data

    # ---------------------------
    # Import Excel or CSV
    # ---------------------------
    def import_data(self):
        path = filedialog.askopenfilename(filetypes=[("Excel/CSV files","*.xlsx *.csv")])
        if not path: return
        try:
            if path.lower().endswith(".csv"):
                df_import = pd.read_csv(path, encoding='utf-8')
            else:
                df_import = pd.read_excel(path, engine="openpyxl")

            required_cols = ["Date","Food","Exercise","Water","Sleep","Weight","Height"]
            if not all(col in df_import.columns for col in required_cols):
                messagebox.showerror("Error", "File is missing required columns!")
                return

            for _, row in df_import.iterrows():
                bmi = round(row["Weight"]/((row["Height"]/100)**2),2)
                insert_row({
                    "Date": row["Date"],
                    "Food": row["Food"],
                    "Exercise": row["Exercise"],
                    "Water": row["Water"],
                    "Sleep": row["Sleep"],
                    "Weight": row["Weight"],
                    "Height": row["Height"],
                    "BMI": bmi
                })

            self.df = read_all_data()
            self.bmi_model, self.risk_model = load_or_train_models(self.df)
            self.refresh_charts()
            self.predict_latest()
            self.update_advice_tab()
            messagebox.showinfo("Import", "Data imported successfully!")

        except Exception as e:
            logging.error(f"Import failed: {e}")
            messagebox.showerror("Error", "Failed to import data:\n" + str(e))
    # ---------------------------
    # Refresh Charts
    # ---------------------------
    def refresh_charts(self):
        if not hasattr(self, "axs"): return
        for ax in self.axs:
            ax.clear()

        df_sorted = self.df.sort_values("Date")
        x = pd.to_datetime(df_sorted["Date"])

        for i, metric in enumerate(self.metrics):
            if self.metric_vars.get(metric, tk.BooleanVar(value=True)).get():
                self.axs[i].plot(x, df_sorted[metric], marker='o', label=metric)
                self.axs[i].set_title(metric)
                self.axs[i].tick_params(axis='x', rotation=45)
                self.axs[i].legend()

        self.fig.tight_layout()
        self.canvas.draw()

    # ---------------------------
    # Predict Latest
    # ---------------------------
    def predict_latest(self):
        if self.df.empty: return
        latest = self.df.iloc[-1]
        features = latest[["Food","Exercise","Water","Sleep","Weight","Height"]].values.reshape(1, -1)

        try:
            self.df.loc[self.df.index[-1], "BMI_Pred"] = round(self.bmi_model.predict(features)[0],2)
            self.df.loc[self.df.index[-1], "Risk_Pred"] = round(self.risk_model.predict(features)[0],2)
        except Exception as e:
            logging.warning(f"Prediction failed: {e}")

        self.update_analysis_tab()

    # ---------------------------
    # Update Analysis Tab
    # ---------------------------
    def update_analysis_tab(self):
        self.analysis_text.delete(1.0, tk.END)
        if self.df.empty: return
        last = self.df.iloc[-1]
        analysis_str = f"Latest Data ({last['Date']}):\n"
        analysis_str += f"Food: {last['Food']} cal\nExercise: {last['Exercise']} min\nWater: {last['Water']} ml\nSleep: {last['Sleep']} hrs\n"
        analysis_str += f"Weight: {last['Weight']} kg, Height: {last['Height']} cm\nBMI: {last['BMI']}\n"
        analysis_str += f"Predicted BMI: {last.get('BMI_Pred','N/A')}, Predicted Risk: {last.get('Risk_Pred','N/A')}\n"
        self.analysis_text.insert(tk.END, analysis_str)

    # ---------------------------
    # Update Advice Tab
    # ---------------------------
    def update_advice_tab(self):
        self.advice_text.delete(1.0, tk.END)
        if self.df.empty: return
        last = self.df.iloc[-1]
        advice = ""
        if last["BMI"] >= 25:
            advice += "Your BMI is high. Consider more exercise and a balanced diet.\n"
        elif last["BMI"] < 18.5:
            advice += "Your BMI is low. Consider nutritious meals to gain healthy weight.\n"
        else:
            advice += "Your BMI is normal. Keep maintaining your lifestyle.\n"
        if last["Sleep"] < 7:
            advice += "Try to get more sleep for better recovery and health.\n"
        if last["Water"] < 2000:
            advice += "Increase water intake to stay hydrated.\n"
        self.advice_text.insert(tk.END, advice)

    # ---------------------------
    # Reminder Loop
    # ---------------------------
    def run_reminder_loop(self):
        if self.reminder_enabled.get():
            now = datetime.now()
            try:
                r_time = datetime.strptime(self.reminder_entry.get(), "%H:%M").time()
                if now.time().hour == r_time.hour and now.time().minute == r_time.minute:
                    messagebox.showinfo("Reminder", "Time to log your health data!")
                    if self.sound_enabled.get():
                        winsound.Beep(1000,500)
            except Exception as e:
                logging.warning(f"Reminder check failed: {e}")
        self.reminder_job = self.root.after(60000, self.run_reminder_loop)  # check every 60 sec

    # ---------------------------
    
# Risk Prediction
    # ---------------------------
    def predict_risk(self, row, return_confidence=False):
        features = row[["Food","Exercise","Water","Sleep","Weight","Height"]].values.reshape(1,-1)
        if self.risk_model:
            try:
                pred = self.risk_model.predict(features)[0]
                label = ["Low","Moderate","High"][int(round(pred))]
                confidence = min(abs(pred-int(round(pred))),1.0)
                return (label, confidence) if return_confidence else label
            except Exception:
                return ("Unknown",0) if return_confidence else "Unknown"
        else:
            return ("Unknown",0) if return_confidence else "Unknown"

    def predict_latest(self):
        self.analysis_text.delete("1.0", tk.END)
        if self.df.empty:
            self.analysis_text.insert(tk.END,"No data available.\n")
            return
        latest = self.df.sort_values("Date").iloc[-1]
        features = latest[["Food","Exercise","Water","Sleep","Weight","Height"]].values.reshape(1,-1)
        if self.bmi_model:
            try: bmi_pred = round(float(self.bmi_model.predict(features)[0]),2)
            except Exception: bmi_pred = latest["BMI"]
        else:
            bmi_pred = latest["BMI"]
        risk_label, conf = self.predict_risk(latest, return_confidence=True)
        self.analysis_text.insert(tk.END,f"Latest Date: {latest['Date']}\nPredicted BMI: {bmi_pred}\nHealth Risk: {risk_label} ({conf*100:.0f}%)\n\n")
        self.analysis_text.insert(tk.END,"Metric trends:\n")
        for col in self.metrics:
            trend = self.analyze_trends(self.df[col]) if col in self.df else "N/A"
            color = "green" if "Improving" in trend else "red" if "Worsening" in trend else "black"
            self.analysis_text.insert(tk.END, f"{col}: ")
            self.analysis_text.insert(tk.END, f"{trend}\n", (color,))
            self.analysis_text.tag_config(color, foreground=color)

    def analyze_trends(self, series: pd.Series) -> str:
        if len(series) < 3: return "Insufficient data"
        moving_avg = series.rolling(3).mean().iloc[-1]
        last = series.iloc[-1]
        if last > moving_avg * 1.03: return "Worsening"
        elif last < moving_avg * 0.97: return "Improving"
        else: return "Stable"
# Run app
# ---------------------------
if __name__ == "__main__":
    ensure_db()
    root = tk.Tk()
    app = SmartHealthDashboard(root)
    root.mainloop()
