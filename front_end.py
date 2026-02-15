import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
from datetime import datetime

from db import PatientsDB, InteractionsDB

class MedicalDiagnosisApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Medical Diagnosis Assistant")
        self.root.geometry("1160x760")
        self.root.configure(bg="#f4f6f8")

        # Database setup
        self.patients_db = PatientsDB()
        self.interactions_db = InteractionsDB()
        self.patients_db.connect()
        self.interactions_db.connect()

        # App state
        self.selected_symptoms = []

        # Theme
        self.setup_styles()

        # Create main container
        self.create_header()
        self.create_notebook()
        self.load_patient_history(show_message=False)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def setup_styles(self):
        """Configure a clean and consistent ttk theme."""
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("App.TNotebook", background="#f4f6f8", borderwidth=0)
        style.configure("App.TNotebook.Tab", padding=[18, 10], font=("Arial", 10, "bold"))
        style.map("App.TNotebook.Tab", background=[("selected", "#ffffff")])

    def on_close(self):
        """Close open database connections before exiting."""
        self.interactions_db.close()
        self.patients_db.close()
        self.root.destroy()

    def create_header(self):
        """Create the header section"""
        header_frame = tk.Frame(self.root, bg="#2c3e50", height=80)
        header_frame.pack(fill="x")
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame, 
            text="🏥 Medical Diagnosis Assistant",
            font=("Arial", 24, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack(pady=20)
    
    def create_notebook(self):
        """Create tabbed interface"""
        self.notebook = ttk.Notebook(self.root, style="App.TNotebook")
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Create tabs
        self.new_consultation_tab = self.create_new_consultation_tab()
        self.patient_history_tab = self.create_patient_history_tab()
        self.search_tab = self.create_search_tab()
        
        self.notebook.add(self.new_consultation_tab, text="New Consultation")
        self.notebook.add(self.patient_history_tab, text="Patient History")
        self.notebook.add(self.search_tab, text="Search Records")
    
    def create_new_consultation_tab(self):
        """Create the new consultation tab"""
        tab = tk.Frame(self.notebook, bg="#f4f6f8")
        
        # Create scrollable frame
        canvas = tk.Canvas(tab, bg="#f4f6f8")
        scrollbar = ttk.Scrollbar(tab, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f4f6f8")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Patient Information Section
        patient_frame = tk.LabelFrame(
            scrollable_frame, 
            text="Patient Information",
            font=("Arial", 12, "bold"),
            bg="#f4f6f8",
            padx=20,
            pady=20
        )
        patient_frame.pack(fill="x", padx=20, pady=10)
        
        # Patient Name
        tk.Label(patient_frame, text="Patient Name:", font=("Arial", 10), bg="#f4f6f8").grid(row=0, column=0, sticky="w", pady=5)
        self.patient_name_entry = tk.Entry(patient_frame, font=("Arial", 10), width=40)
        self.patient_name_entry.grid(row=0, column=1, pady=5, padx=10)
        
        # Patient ID
        tk.Label(patient_frame, text="Patient ID:", font=("Arial", 10), bg="#f4f6f8").grid(row=1, column=0, sticky="w", pady=5)
        self.patient_id_entry = tk.Entry(patient_frame, font=("Arial", 10), width=40)
        self.patient_id_entry.grid(row=1, column=1, pady=5, padx=10)
        
        # Age
        tk.Label(patient_frame, text="Age:", font=("Arial", 10), bg="#f4f6f8").grid(row=2, column=0, sticky="w", pady=5)
        self.age_entry = tk.Entry(patient_frame, font=("Arial", 10), width=40)
        self.age_entry.grid(row=2, column=1, pady=5, padx=10)
        
        # Gender
        tk.Label(patient_frame, text="Gender:", font=("Arial", 10), bg="#f4f6f8").grid(row=3, column=0, sticky="w", pady=5)
        self.gender_var = tk.StringVar(value="Select")
        gender_dropdown = ttk.Combobox(
            patient_frame, 
            textvariable=self.gender_var,
            values=["Male", "Female", "Other"],
            state="readonly",
            font=("Arial", 10),
            width=37
        )
        gender_dropdown.grid(row=3, column=1, pady=5, padx=10)
        
        # Symptoms Section
        symptoms_frame = tk.LabelFrame(
            scrollable_frame,
            text="Symptoms",
            font=("Arial", 12, "bold"),
            bg="#f4f6f8",
            padx=20,
            pady=20
        )
        symptoms_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Load symptoms from file
        self.all_symptoms = self.load_symptoms_from_file()
        self.selected_symptoms = []
        
        # Search bar for symptoms
        search_label_frame = tk.Frame(symptoms_frame, bg="#f4f6f8")
        search_label_frame.pack(fill="x", pady=5)
        
        tk.Label(
            search_label_frame, 
            text="Search & Select Symptoms:",
            font=("Arial", 10),
            bg="#f4f6f8"
        ).pack(side="left")
        
        tk.Label(
            search_label_frame, 
            text="(Type to search, press Enter to add)",
            font=("Arial", 8, "italic"),
            bg="#f4f6f8",
            fg="#7f8c8d"
        ).pack(side="left", padx=10)
        
        # Search entry with autocomplete
        self.symptom_search_var = tk.StringVar()
        self.symptom_search_var.trace('w', self.update_symptom_suggestions)
        
        self.symptom_entry = tk.Entry(
            symptoms_frame,
            textvariable=self.symptom_search_var,
            font=("Arial", 11),
            width=50
        )
        self.symptom_entry.pack(fill="x", pady=5)
        self.symptom_entry.bind('<Return>', self.add_symptom)
        self.symptom_entry.bind('<Down>', self.focus_listbox)
        
        # Listbox for suggestions
        self.suggestion_listbox = tk.Listbox(
            symptoms_frame,
            font=("Arial", 10),
            height=6,
            selectmode=tk.SINGLE
        )
        self.suggestion_listbox.pack(fill="x", pady=5)
        self.suggestion_listbox.bind('<Return>', self.add_symptom_from_listbox)
        self.suggestion_listbox.bind('<Double-Button-1>', self.add_symptom_from_listbox)
        
        # Selected symptoms display (as chips/tags)
        selected_label_frame = tk.Frame(symptoms_frame, bg="#f4f6f8")
        selected_label_frame.pack(fill="x", pady=(10, 5))
        
        tk.Label(
            selected_label_frame,
            text="Selected Symptoms:",
            font=("Arial", 10, "bold"),
            bg="#f4f6f8"
        ).pack(side="left")
        
        clear_all_btn = tk.Button(
            selected_label_frame,
            text="Clear All",
            font=("Arial", 8),
            bg="#e74c3c",
            fg="white",
            command=self.clear_all_symptoms,
            cursor="hand2",
            padx=10,
            pady=2
        )
        clear_all_btn.pack(side="right")
        
        # Frame to hold symptom chips
        self.symptoms_display_frame = tk.Frame(symptoms_frame, bg="white", relief="sunken", bd=1)
        self.symptoms_display_frame.pack(fill="both", expand=True, pady=5)
        
        # Canvas for scrollable symptoms
        self.symptoms_canvas = tk.Canvas(self.symptoms_display_frame, bg="white", height=150)
        symptoms_scrollbar = ttk.Scrollbar(self.symptoms_display_frame, orient="vertical", command=self.symptoms_canvas.yview)
        self.symptoms_chips_frame = tk.Frame(self.symptoms_canvas, bg="white")
        
        self.symptoms_chips_frame.bind(
            "<Configure>",
            lambda e: self.symptoms_canvas.configure(scrollregion=self.symptoms_canvas.bbox("all"))
        )
        
        self.symptoms_canvas.create_window((0, 0), window=self.symptoms_chips_frame, anchor="nw")
        self.symptoms_canvas.configure(yscrollcommand=symptoms_scrollbar.set)
        
        self.symptoms_canvas.pack(side="left", fill="both", expand=True)
        symptoms_scrollbar.pack(side="right", fill="y")
        
        # Buttons
        button_frame = tk.Frame(symptoms_frame, bg="#f4f6f8")
        button_frame.pack(fill="x", pady=10)
        
        analyze_btn = tk.Button(
            button_frame,
            text="🔍 Analyze Symptoms (AI)",
            font=("Arial", 11, "bold"),
            bg="#3498db",
            fg="white",
            command=self.analyze_symptoms,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        analyze_btn.pack(side="left", padx=5)
        
        save_btn = tk.Button(
            button_frame,
            text="💾 Save Consultation",
            font=("Arial", 11, "bold"),
            bg="#27ae60",
            fg="white",
            command=self.save_consultation,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        save_btn.pack(side="left", padx=5)
        
        clear_btn = tk.Button(
            button_frame,
            text="🗑️ Clear Form",
            font=("Arial", 11, "bold"),
            bg="#e74c3c",
            fg="white",
            command=self.clear_form,
            padx=20,
            pady=10,
            cursor="hand2"
        )
        clear_btn.pack(side="left", padx=5)
        
        # Diagnosis Results Section
        results_frame = tk.LabelFrame(
            scrollable_frame,
            text="AI Diagnosis Results",
            font=("Arial", 12, "bold"),
            bg="#f4f6f8",
            padx=20,
            pady=20
        )
        results_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            font=("Arial", 10),
            height=10,
            wrap=tk.WORD,
            state="disabled",
            bg="#ecf0f1"
        )
        self.results_text.pack(fill="both", expand=True, pady=5)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        return tab
    
    def create_patient_history_tab(self):
        """Create the patient history tab"""
        tab = tk.Frame(self.notebook, bg="#f4f6f8")
        
        # Controls frame
        controls_frame = tk.Frame(tab, bg="#f4f6f8")
        controls_frame.pack(fill="x", padx=20, pady=10)
        
        refresh_btn = tk.Button(
            controls_frame,
            text="🔄 Refresh History",
            font=("Arial", 10, "bold"),
            bg="#3498db",
            fg="white",
            command=self.load_patient_history,
            padx=15,
            pady=8,
            cursor="hand2"
        )
        refresh_btn.pack(side="left", padx=5)
        
        delete_btn = tk.Button(
            controls_frame,
            text="🗑️ Delete Selected",
            font=("Arial", 10, "bold"),
            bg="#e74c3c",
            fg="white",
            command=self.delete_record,
            padx=15,
            pady=8,
            cursor="hand2"
        )
        delete_btn.pack(side="left", padx=5)
        
        export_btn = tk.Button(
            controls_frame,
            text="📄 Generate Report",
            font=("Arial", 10, "bold"),
            bg="#27ae60",
            fg="white",
            command=self.generate_report,
            padx=15,
            pady=8,
            cursor="hand2"
        )
        export_btn.pack(side="left", padx=5)
        
        # History display
        history_frame = tk.Frame(tab, bg="#f4f6f8")
        history_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Create Treeview
        columns = ("ID", "Patient Name", "Age", "Date", "Symptoms", "Diagnosis")
        self.history_tree = ttk.Treeview(history_frame, columns=columns, show="headings", height=20)
        
        # Define headings
        for col in columns:
            self.history_tree.heading(col, text=col)
            self.history_tree.column(col, width=150)
        
        # Scrollbars
        vsb = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        hsb = ttk.Scrollbar(history_frame, orient="horizontal", command=self.history_tree.xview)
        self.history_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.history_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        
        history_frame.grid_rowconfigure(0, weight=1)
        history_frame.grid_columnconfigure(0, weight=1)
        
        return tab
    
    def create_search_tab(self):
        """Create the search tab"""
        tab = tk.Frame(self.notebook, bg="#f4f6f8")
        
        # Search controls
        search_frame = tk.LabelFrame(
            tab,
            text="Search Criteria",
            font=("Arial", 12, "bold"),
            bg="#f4f6f8",
            padx=20,
            pady=20
        )
        search_frame.pack(fill="x", padx=20, pady=10)
        
        tk.Label(search_frame, text="Search by:", font=("Arial", 10), bg="#f4f6f8").grid(row=0, column=0, sticky="w", pady=5)
        
        self.search_type_var = tk.StringVar(value="Patient Name")
        search_type_dropdown = ttk.Combobox(
            search_frame,
            textvariable=self.search_type_var,
            values=["Patient Name", "Patient ID", "Symptom", "Diagnosis", "Date"],
            state="readonly",
            font=("Arial", 10),
            width=20
        )
        search_type_dropdown.grid(row=0, column=1, pady=5, padx=10)
        
        tk.Label(search_frame, text="Search term:", font=("Arial", 10), bg="#f4f6f8").grid(row=1, column=0, sticky="w", pady=5)
        self.search_entry = tk.Entry(search_frame, font=("Arial", 10), width=40)
        self.search_entry.grid(row=1, column=1, pady=5, padx=10)
        
        search_btn = tk.Button(
            search_frame,
            text="🔍 Search",
            font=("Arial", 10, "bold"),
            bg="#3498db",
            fg="white",
            command=self.search_records,
            padx=20,
            pady=8,
            cursor="hand2"
        )
        search_btn.grid(row=2, column=0, columnspan=2, pady=10)
        
        # Search results
        results_frame = tk.LabelFrame(
            tab,
            text="Search Results",
            font=("Arial", 12, "bold"),
            bg="#f4f6f8",
            padx=20,
            pady=20
        )
        results_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        self.search_results_text = scrolledtext.ScrolledText(
            results_frame,
            font=("Arial", 10),
            wrap=tk.WORD,
            state="disabled"
        )
        self.search_results_text.pack(fill="both", expand=True)
        
        return tab
    
    def load_symptoms_from_file(self):
        """Load symptoms from symp.txt file"""
        try:
            with open('symp.txt', 'r', encoding='utf-8') as f:
                symptoms = [line.strip() for line in f.readlines() if line.strip()]
            return symptoms
        except FileNotFoundError:
            # Create a sample file if it doesn't exist
            sample_symptoms = [
                "Fever",
                "Cough",
                "Headache",
                "Nausea",
                "Vomiting",
                "Diarrhea",
                "Fatigue",
                "Chest Pain",
                "Shortness of Breath",
                "Abdominal Pain",
                "Sore Throat",
                "Runny Nose",
                "Body Aches",
                "Chills",
                "Dizziness"
            ]
            with open('symp.txt', 'w', encoding='utf-8') as f:
                f.write('\n'.join(sample_symptoms))
            return sample_symptoms
        except Exception as e:
            messagebox.showerror("Error", f"Could not load symptoms: {str(e)}")
            return []
    
    def update_symptom_suggestions(self, *args):
        """Update the suggestion listbox based on search input"""
        search_term = self.symptom_search_var.get().lower()
        
        # Clear current suggestions
        self.suggestion_listbox.delete(0, tk.END)
        
        if not search_term:
            # Show all symptoms if search is empty
            for symptom in self.all_symptoms[:20]:  # Show first 20
                self.suggestion_listbox.insert(tk.END, symptom)
        else:
            # Filter symptoms based on search
            matches = [s for s in self.all_symptoms if search_term in s.lower()]
            for symptom in matches[:20]:  # Show top 20 matches
                self.suggestion_listbox.insert(tk.END, symptom)
    
    def focus_listbox(self, event):
        """Move focus to the listbox when Down arrow is pressed"""
        if self.suggestion_listbox.size() > 0:
            self.suggestion_listbox.focus_set()
            self.suggestion_listbox.selection_clear(0, tk.END)
            self.suggestion_listbox.selection_set(0)
            self.suggestion_listbox.activate(0)
    
    def add_symptom(self, event):
        """Add symptom from entry when Enter is pressed"""
        symptom = self.symptom_search_var.get().strip()
        
        if not symptom:
            return
        
        # Check if it's in the suggestions
        if self.suggestion_listbox.size() > 0:
            # Get first suggestion
            symptom = self.suggestion_listbox.get(0)
        
        if symptom and symptom not in self.selected_symptoms:
            self.selected_symptoms.append(symptom)
            self.display_symptom_chip(symptom)
            self.symptom_search_var.set("")
            self.update_symptom_suggestions()
    
    def add_symptom_from_listbox(self, event):
        """Add symptom when selected from listbox"""
        selection = self.suggestion_listbox.curselection()
        if selection:
            symptom = self.suggestion_listbox.get(selection[0])
            if symptom not in self.selected_symptoms:
                self.selected_symptoms.append(symptom)
                self.display_symptom_chip(symptom)
                self.symptom_search_var.set("")
                self.symptom_entry.focus_set()
                self.update_symptom_suggestions()
    
    def display_symptom_chip(self, symptom):
        """Display a symptom as a removable chip/tag"""
        chip_frame = tk.Frame(self.symptoms_chips_frame, bg="#3498db", relief="raised", bd=1)
        chip_frame.pack(side="left", padx=3, pady=3)
        
        label = tk.Label(
            chip_frame,
            text=symptom,
            font=("Arial", 9),
            bg="#3498db",
            fg="white",
            padx=8,
            pady=4
        )
        label.pack(side="left")
        
        remove_btn = tk.Button(
            chip_frame,
            text="✕",
            font=("Arial", 8, "bold"),
            bg="#e74c3c",
            fg="white",
            command=lambda: self.remove_symptom(symptom, chip_frame),
            cursor="hand2",
            padx=4,
            pady=2,
            bd=0
        )
        remove_btn.pack(side="left", padx=(2, 0))
    
    def remove_symptom(self, symptom, chip_frame):
        """Remove a symptom from selected list"""
        if symptom in self.selected_symptoms:
            self.selected_symptoms.remove(symptom)
        chip_frame.destroy()
    
    def clear_all_symptoms(self):
        """Clear all selected symptoms"""
        self.selected_symptoms = []
        for widget in self.symptoms_chips_frame.winfo_children():
            widget.destroy()
    
    def get_selected_symptoms_text(self):
        """Get selected symptoms as formatted text"""
        return '\n'.join(self.selected_symptoms)
    
    def analyze_symptoms(self):
        """Generate deterministic placeholder diagnosis from selected symptoms."""
        symptoms = self.selected_symptoms

        if not symptoms:
            messagebox.showwarning("Warning", "Please select symptoms first!")
            return

        symptom_set = {sym.lower() for sym in symptoms}
        suggested_diseases = []
        if "fever" in symptom_set and "cough" in symptom_set:
            suggested_diseases.append(("Upper Respiratory Infection", 0.78))
        if "headache" in symptom_set and "nausea" in symptom_set:
            suggested_diseases.append(("Migraine", 0.74))
        if "chest pain" in symptom_set:
            suggested_diseases.append(("Cardiovascular Concern", 0.69))
        if not suggested_diseases:
            suggested_diseases.append(("General Viral Syndrome", 0.55))

        diagnosis_lines = [f"• {name} (confidence: {int(score * 100)}%)" for name, score in suggested_diseases]
        recommendations = [
            "• Perform focused physical examination.",
            "• Confirm with lab tests when clinically indicated.",
            "• Review red-flag symptoms and monitor progression.",
        ]

        analysis_text = (
            "CLINICAL DECISION SUPPORT (PLACEHOLDER MODEL)\n"
            "This is a deterministic local rule engine, ready to be replaced by your AI backend.\n\n"
            f"Symptoms captured: {', '.join(symptoms)}\n\n"
            "Suggested diagnoses:\n"
            + "\n".join(diagnosis_lines)
            + "\n\nRecommended actions:\n"
            + "\n".join(recommendations)
        )

        self.results_text.config(state="normal")
        self.results_text.delete("1.0", tk.END)
        self.results_text.insert("1.0", analysis_text)
        self.results_text.config(state="disabled")

    def save_consultation(self):
        """Save patient + consultation into sqlite backend."""
        patient_name = self.patient_name_entry.get().strip()
        age_raw = self.age_entry.get().strip()
        gender = self.gender_var.get().strip()
        phone = self.patient_id_entry.get().strip()
        symptoms = list(self.selected_symptoms)
        diagnosis_text = self.results_text.get("1.0", tk.END).strip()

        if not patient_name:
            messagebox.showwarning("Validation", "Patient name is required.")
            return
        if not age_raw.isdigit():
            messagebox.showwarning("Validation", "Age must be a valid number.")
            return
        age = int(age_raw)
        if age < 0 or age > 130:
            messagebox.showwarning("Validation", "Age must be between 0 and 130.")
            return
        if gender not in {"Male", "Female", "Other"}:
            messagebox.showwarning("Validation", "Please select a valid gender.")
            return
        if not symptoms:
            messagebox.showwarning("Validation", "Please add at least one symptom.")
            return

        if not diagnosis_text:
            self.analyze_symptoms()
            diagnosis_text = self.results_text.get("1.0", tk.END).strip()

        primary_diagnosis = diagnosis_text.splitlines()[4].replace("• ", "") if len(diagnosis_text.splitlines()) > 4 else "Pending assessment"

        try:
            patient_reg = self.patients_db.add_patient(
                name=patient_name,
                age=age,
                sex=gender,
                phone=phone,
            )
            self.interactions_db.add_interaction(
                patient_id=patient_reg,
                causes=["Pending clinical interview"],
                clinical_examination=["Pending physical examination"],
                clinical_presentation=symptoms,
                lab_investigation=["To be ordered"],
                diseases=[primary_diagnosis],
            )
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not save consultation: {exc}")
            return

        self.load_patient_history(show_message=False)
        messagebox.showinfo(
            "Saved",
            f"Consultation saved successfully.\nPatient Reg No: {patient_reg}",
        )

    def clear_form(self):
        """Clear all form fields."""
        self.patient_name_entry.delete(0, tk.END)
        self.patient_id_entry.delete(0, tk.END)
        self.age_entry.delete(0, tk.END)
        self.gender_var.set("Select")
        self.clear_all_symptoms()
        self.symptom_search_var.set("")
        self.results_text.config(state="normal")
        self.results_text.delete("1.0", tk.END)
        self.results_text.config(state="disabled")

    def load_patient_history(self, show_message: bool = True):
        """Load latest consultation history from database."""
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)

        try:
            rows = self.interactions_db.get_consultation_history(limit=300)
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not load history: {exc}")
            return

        for row in rows:
            self.history_tree.insert(
                "",
                tk.END,
                values=(
                    row["interaction_id"],
                    row["name"],
                    row["age"],
                    row["interaction_time"].split(" ")[0],
                    ", ".join(row["clinical_presentation"][:3]),
                    ", ".join(row["diseases"][:2]) if row["diseases"] else "Pending",
                ),
            )

        if show_message:
            messagebox.showinfo("Patient History", f"Loaded {len(rows)} consultation record(s).")

    def delete_record(self):
        """Delete selected consultation record from database."""
        selected_item = self.history_tree.selection()
        if not selected_item:
            messagebox.showwarning("Warning", "Please select a record to delete!")
            return

        record_data = self.history_tree.item(selected_item[0])["values"]
        interaction_id = int(record_data[0])
        patient_name = record_data[1]

        confirm = messagebox.askyesno(
            "Confirm Delete",
            f"Delete consultation #{interaction_id} for {patient_name}?",
        )
        if not confirm:
            return

        try:
            self.interactions_db.delete_interaction(interaction_id)
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not delete record: {exc}")
            return

        self.history_tree.delete(selected_item)
        messagebox.showinfo("Delete Record", "Record deleted successfully.")

    def search_records(self):
        """Search consultation records in sqlite backend."""
        search_type = self.search_type_var.get()
        search_term = self.search_entry.get().strip()

        if not search_term:
            messagebox.showwarning("Warning", "Please enter a search term!")
            return

        try:
            results = self.interactions_db.search_consultations(search_type, search_term, limit=200)
        except Exception as exc:
            messagebox.showerror("Database Error", f"Could not search records: {exc}")
            return

        self.search_results_text.config(state="normal")
        self.search_results_text.delete("1.0", tk.END)

        if not results:
            self.search_results_text.insert("1.0", "No records found.")
            self.search_results_text.config(state="disabled")
            return

        lines = [f"Found {len(results)} record(s) for '{search_term}' in {search_type}.", ""]
        for idx, row in enumerate(results, start=1):
            lines.extend([
                f"{idx}. Consultation #{row['interaction_id']} | Patient #{row['patient_id']} - {row['name']}",
                f"   Date: {row['interaction_time']}",
                f"   Symptoms: {', '.join(row['clinical_presentation']) or 'N/A'}",
                f"   Diagnoses: {', '.join(row['diseases']) or 'Pending'}",
                "",
            ])

        self.search_results_text.insert("1.0", "\n".join(lines))
        self.search_results_text.config(state="disabled")

    def generate_report(self):
        """Generate simple text report for selected record (placeholder export)."""
        selected_item = self.history_tree.selection()

        if not selected_item:
            messagebox.showwarning("Warning", "Please select a record to generate report!")
            return

        values = self.history_tree.item(selected_item[0])["values"]
        report = (
            "Consultation Report\n"
            "-------------------\n"
            f"Consultation ID: {values[0]}\n"
            f"Patient Name: {values[1]}\n"
            f"Age: {values[2]}\n"
            f"Date: {values[3]}\n"
            f"Symptoms: {values[4]}\n"
            f"Diagnosis: {values[5]}\n"
            "\nNote: PDF export can be added later."
        )

        messagebox.showinfo("Generated Report", report)



def main():
    root = tk.Tk()
    app = MedicalDiagnosisApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()