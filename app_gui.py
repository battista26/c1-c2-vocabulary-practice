import tkinter as tk
from tkinter import messagebox
import pandas as pd
import requests
import random
import threading 

class IELTSApp:
    def __init__(self, root):
        self.root = root
        self.root.title("C1-C2 Vocabulary Trainer")
        self.root.geometry("500x400")
        
        # Data storage
        self.words = []
        self.current_word = ""
        self.definition = ""
        
        # UI Elements
        
        self.lbl_status = tk.Label(root, text="Initializing...", font=("Arial", 10), fg="gray")
        self.lbl_status.pack(pady=10)

        self.lbl_prompt = tk.Label(root, text="...", font=("Arial", 16, "bold"))
        self.lbl_prompt.pack(pady=20)

        self.entry_input = tk.Entry(root, font=("Arial", 14))
        self.entry_input.pack(pady=5)
        # 'Enter' key to check spelling
        self.entry_input.bind('<Return>', self.check_spelling) 

        self.btn_check = tk.Button(root, text="Check Spelling", command=self.check_spelling, bg="#dddddd")
        self.btn_check.pack(pady=10)

        self.txt_definition = tk.Text(root, height=6, width=50, wrap="word", font=("Arial", 10))
        self.txt_definition.pack(pady=20)
        self.txt_definition.insert("1.0", "Definition will appear here...")
        self.txt_definition.config(state="disabled") 

        self.btn_next = tk.Button(root, text="Next Word (Press '1')", command=self.next_word, bg="#4CAF50", fg="white", font=("Arial", 12, "bold"))
        self.btn_next.pack(side="bottom", pady=20)

        self.root.bind('1', self.next_word)

        # Load Data LAST
        self.load_data('ENGLISH_CERF_WORDS.csv')
        # Automatically show the first word on start
        self.next_word() 

    def load_data(self, file_path):
        try:
            df = pd.read_csv(file_path, on_bad_lines='skip')
            df.columns = [c.strip().lower() for c in df.columns]
            
            word_col = next((c for c in df.columns if 'word' in c), None)
            level_col = next((c for c in df.columns if 'cefr' in c or 'level' in c), None)
            
            if word_col and level_col:
                df_adv = df[df[level_col].astype(str).str.contains('C1|C2', case=False, na=False)]
                self.words = df_adv[word_col].tolist()
                self.lbl_status.config(text=f"Loaded {len(self.words)} C1/C2 words.")
            else:
                messagebox.showerror("Error", "Could not find 'word' or 'cefr' columns in CSV.")
        except FileNotFoundError:
            messagebox.showerror("Error", "CSV file not found.")

    def next_word(self, event=None):
        if not self.words:
            return
        
        self.current_word = random.choice(self.words)
        
        self.lbl_prompt.config(text=f"Type: {self.current_word}") 
        
        self.entry_input.delete(0, tk.END)
        self.entry_input.focus()
        self.lbl_status.config(text="Type the word above correctly.")
        
        self.txt_definition.config(state="normal")
        self.txt_definition.delete("1.0", tk.END)
        self.txt_definition.insert("1.0", "Definition will appear here...")
        self.txt_definition.config(state="disabled")

    def check_spelling(self, event=None):
        user_input = self.entry_input.get().strip()
        
        if user_input.lower() == self.current_word.lower():
            self.lbl_status.config(text="Correct! Fetching definition...", fg="green")
            threading.Thread(target=self.fetch_definition).start()
        else:
            self.lbl_status.config(text=f"Incorrect. Try again.", fg="red")

    def fetch_definition(self):
        definition_text = None
        
        # Try Primary Dictionary (DictionaryAPI)
        try:
            url_primary = f"https://api.dictionaryapi.dev/api/v2/entries/en/{self.current_word}"
            response = requests.get(url_primary)
            if response.status_code == 200:
                data = response.json()
                definition_text = data[0]['meanings'][0]['definitions'][0]['definition']
        except:
            pass # Just move to step 2

        # Try Backup Dictionary (Datamuse) if Primary failed
        if not definition_text:
            try:
                # md=d tells Datamuse to return definitions
                url_backup = f"https://api.datamuse.com/words?sp={self.current_word}&md=d&max=1"
                response = requests.get(url_backup)
                if response.status_code == 200:
                    data = response.json()
                    if data and 'defs' in data[0]:
                        # Datamuse format is "n\tDefinition", so we split to remove the part of speech
                        raw_def = data[0]['defs'][0]
                        definition_text = raw_def.split('\t')[-1] 
            except:
                pass

        # Final check if both failed
        if not definition_text:
            definition_text = "Definition not found in any source."

        # Try to get example from Tatoeba (Always try this)
        example_text = "No example found."
        try:
            url_ex = f"https://tatoeba.org/en/api_v0/search?from=eng&query={self.current_word}&trans_filter=limit&limit=1"
            response_ex = requests.get(url_ex)
            if response_ex.status_code == 200:
                data_ex = response_ex.json()
                if data_ex.get('results'):
                    example_text = data_ex['results'][0]['text']
        except:
            pass

        # Combine and Send to UI
        full_text = f"Meaning:\n{definition_text}\n\nExample:\n\"{example_text}\""
        self.root.after(0, lambda: self.update_definition_ui(full_text))

    def update_definition_ui(self, text):
        self.txt_definition.config(state="normal")
        self.txt_definition.delete("1.0", tk.END)
        self.txt_definition.insert("1.0", text)
        self.txt_definition.config(state="disabled")

if __name__ == "__main__":
    root = tk.Tk()
    app = IELTSApp(root)
    root.mainloop()