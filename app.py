import tkinter as tk
from tkinter import messagebox
from functools import partial
import json, os

USERS_FILE = "users_data.json"

THEMES = {
    "Default": {"bg":"#f0f0f0","card_bg":"white","progress_start":"#96ff96","progress_end":"#33cc33","cost":0},
    "Ocean": {"bg":"#a0d8f0","card_bg":"#ffffff","progress_start":"#00ffff","progress_end":"#0066cc","cost":10},
    "Sunset": {"bg":"#ffd1a4","card_bg":"#fff0e0","progress_start":"#ff7f50","progress_end":"#ff4500","cost":15},
}

# ---------- Classes ----------
class SubGoal:
    def __init__(self, name, completed=False, rewarded=False):
        self.name = name
        self.completed = completed
        self.rewarded = rewarded

    def to_dict(self):
        return {"name": self.name, "completed": self.completed, "rewarded": self.rewarded}

    @staticmethod
    def from_dict(data):
        return SubGoal(
            data.get("name", "Unnamed Subgoal"),
            data.get("completed", False),
            data.get("rewarded", False)
        )

class Goal:
    def __init__(self, name, timeframe="short-term", subgoals=None, done=False):
        self.name = name
        self.timeframe = timeframe
        self.subgoals = subgoals if subgoals else []
        self.progress = 0
        self.coins = 0
        self.done = done
        self.update_progress()

    def add_subgoal(self, sg):
        self.subgoals.append(sg)
        self.update_progress()

    def update_progress(self):
        total = len(self.subgoals)
        if total == 0:
            self.progress = 0
        else:
            completed = sum(1 for sg in self.subgoals if sg.completed)
            self.progress = completed / total * 100
        self.done = self.progress >= 100

    def reward_coins(self):
        for sg in self.subgoals:
            if sg.completed and not sg.rewarded:
                self.coins += 1
                sg.rewarded = True

    def to_dict(self):
        return {
            "name": self.name,
            "timeframe": self.timeframe,
            "subgoals": [sg.to_dict() for sg in self.subgoals],
            "done": self.done,
            "coins": self.coins
        }

    @staticmethod
    def from_dict(data):
        g = Goal(
            data.get("name", "Unnamed Goal"),
            data.get("timeframe", "short-term"),
            [SubGoal.from_dict(sg) for sg in data.get("subgoals", [])],
            data.get("done", False)
        )
        g.coins = data.get("coins", 0)
        return g

class User:
    def __init__(self, username, password, goals=None):
        self.username = username
        self.password = password
        self.goals = goals if goals else []

    def to_dict(self):
        return {"username": self.username, "password": self.password, "goals":[g.to_dict() for g in self.goals]}

    @staticmethod
    def from_dict(data):
        return User(data["username"], data["password"], [Goal.from_dict(g) for g in data.get("goals", [])])

# ---------- App ----------
class GoalApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Goal Tracker")
        self.users = []
        self.current_user = None
        self.current_theme = THEMES["Default"]
        self.show_done = False   # <-- پیش‌فرض روی Ongoing
        self.load_users()
        if not self.current_user:
            self.login_window()

    # ---------- Login ----------
    def login_window(self):
        self.clear_root()
        frame = tk.Frame(self.root, padx=10, pady=10)
        frame.pack()
        tk.Label(frame, text="Username:").grid(row=0, column=0)
        username_entry = tk.Entry(frame); username_entry.grid(row=0, column=1)
        tk.Label(frame, text="Password:").grid(row=1, column=0)
        password_entry = tk.Entry(frame, show="*"); password_entry.grid(row=1, column=1)

        def sign_in():
            u = username_entry.get().strip(); p = password_entry.get().strip()
            for user in self.users:
                if user.username == u and user.password == p:
                    self.current_user = user
                    self.save_users()
                    self.display_goals()
                    return
            messagebox.showerror("Error", "Username or password incorrect.")

        def sign_up():
            u = username_entry.get().strip(); p = password_entry.get().strip()
            if any(us.username == u for us in self.users): messagebox.showerror("Error","Username exists."); return
            new_user = User(u,p)
            self.users.append(new_user)
            self.current_user = new_user
            self.save_users()
            self.display_goals()

        tk.Button(frame, text="Sign In", command=sign_in).grid(row=2, column=0, pady=5)
        tk.Button(frame, text="Sign Up", command=sign_up).grid(row=2, column=1, pady=5)

    # ---------- Main Display ----------
    def display_goals(self):
        if not self.current_user: return
        self.clear_root()

        top_frame = tk.Frame(self.root, bg=self.current_theme["bg"]); top_frame.pack(fill="x", pady=5)
        tk.Label(top_frame, text=f"{self.current_user.username}", bg=self.current_theme["bg"], font=("Arial",12,"bold")).pack(side="left", padx=10)
        self.coin_label = tk.Label(top_frame, text=f"Coins: {self.total_coins()}", bg=self.current_theme["bg"], font=("Arial",12))
        self.coin_label.pack(side="left", padx=10)
        tk.Button(top_frame, text="Sign Out", command=self.sign_out).pack(side="right", padx=10)
        tk.Button(top_frame, text="Toggle Done/Ongoing", command=self.toggle_done).pack(side="right", padx=10)
        tk.Button(top_frame, text="Shop", command=self.open_shop).pack(side="right", padx=10)
        tk.Button(self.root, text="Add Goal", command=self.add_goal).pack(pady=5)

        if self.show_done:
            done_frame = tk.Frame(self.root, bg=self.current_theme["bg"]); done_frame.pack(fill="both", expand=True)
            for g in self.current_user.goals:
                if g.done: self.create_goal_card(g, done_frame)
        else:
            # ستون‌ها با عرض مساوی
            columns_frame = tk.Frame(self.root, bg=self.current_theme["bg"])
            columns_frame.pack(fill="both", expand=True, padx=5, pady=5)

            short_frame = tk.Frame(columns_frame, bg=self.current_theme["bg"])
            short_frame.pack(side="left", fill="both", expand=True, padx=5)
            medium_frame = tk.Frame(columns_frame, bg=self.current_theme["bg"])
            medium_frame.pack(side="left", fill="both", expand=True, padx=5)
            long_frame = tk.Frame(columns_frame, bg=self.current_theme["bg"])
            long_frame.pack(side="left", fill="both", expand=True, padx=5)

            tk.Label(short_frame, text="Short-term", bg=self.current_theme["bg"], font=("Arial",12,"bold")).pack(pady=5)
            tk.Label(medium_frame, text="Medium-term", bg=self.current_theme["bg"], font=("Arial",12,"bold")).pack(pady=5)
            tk.Label(long_frame, text="Long-term", bg=self.current_theme["bg"], font=("Arial",12,"bold")).pack(pady=5)

            for g in self.current_user.goals:
                if not g.done:
                    if g.timeframe == "short-term": self.create_goal_card(g, short_frame)
                    elif g.timeframe == "medium-term": self.create_goal_card(g, medium_frame)
                    elif g.timeframe == "long-term": self.create_goal_card(g, long_frame)

    # ---------- Toggle Done/Ongoing ----------
    def toggle_done(self): self.show_done = not self.show_done; self.display_goals()

    # ---------- Add Goal ----------
    def add_goal(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Goal")
        dialog.grab_set()
        tk.Label(dialog, text="Goal Name:").pack(pady=5)
        name_var = tk.StringVar()
        tk.Entry(dialog, textvariable=name_var).pack(pady=5)
        tk.Label(dialog, text="Timeframe:").pack(pady=5)
        timeframe_var = tk.StringVar(value="short-term")
        tk.OptionMenu(dialog, timeframe_var, "short-term", "medium-term", "long-term").pack(pady=5)

        def confirm():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Input Error", "Enter goal name")
                return
            new_goal = Goal(name, timeframe_var.get())
            self.current_user.goals.append(new_goal)
            self.save_users()
            self.display_goals()
            dialog.destroy()

        tk.Button(dialog, text="Add Goal", command=confirm).pack(pady=10)

    # ---------- Add Subgoal ----------
    def add_subgoal_dialog(self, goal):
        dialog = tk.Toplevel(self.root)
        dialog.title("Add Subgoal")
        dialog.grab_set()
        tk.Label(dialog,text="Subgoal Name:").pack(pady=5)
        name_var = tk.StringVar()
        tk.Entry(dialog, textvariable=name_var).pack(pady=5)

        def confirm():
            name = name_var.get().strip()
            if not name:
                messagebox.showwarning("Input Error","Enter subgoal name")
                return
            goal.add_subgoal(SubGoal(name))
            self.save_users()
            self.display_goals()
            dialog.destroy()

        tk.Button(dialog,text="Add Subgoal",command=confirm).pack(pady=10)

    # ---------- Create Goal Card ----------
    def create_goal_card(self, goal, parent):
        width = 280
        base_height = 60
        sg_height = 25
        height = base_height + sg_height * len(goal.subgoals) + 40
        r = 15
        canvas = tk.Canvas(parent, width=width+10, height=height+10, bg=self.current_theme["bg"], highlightthickness=0)
        canvas.pack(pady=5)

        def rounded_rect(x1, y1, x2, y2, radius, **kwargs):
            points = [x1+radius, y1, x2-radius, y1, x2, y1+radius, x2, y2-radius, x2-radius, y2, x1+radius, y2, x1, y2-radius, x1, y1+radius]
            return canvas.create_polygon(points, smooth=True, **kwargs)

        rounded_rect(0, 0, width-5, height-5, r, fill=self.current_theme["card_bg"], outline="")
        canvas.create_text(width/2, 20, text=goal.name, font=("Arial", 12, "bold"))

        bar_width = width - 40
        bar_height = 15
        progress = goal.progress / 100
        canvas.create_rectangle(20, 40, 20+bar_width, 40+bar_height, fill="#ddd", outline="")

        def draw_gradient_bar(x, y, width, height, progress):
            for i in range(int(width*progress)):
                ratio = i / width
                if ratio < 0.5:
                    r = 255; g = int(255 * (ratio/0.5)); b = 0
                else:
                    r = int(255 * (1 - (ratio-0.5)/0.5)); g = 255; b = 0
                color = f'#{r:02x}{g:02x}{b:02x}'
                canvas.create_line(x+i, y, x+i, y+height, fill=color)
        draw_gradient_bar(20, 40, bar_width, bar_height, progress)
        canvas.create_rectangle(20, 40, 20+bar_width, 40+bar_height, outline="#888", width=1)

        del_label = tk.Label(canvas, text="×", fg="red", bg=self.current_theme["card_bg"], font=("Arial",12,"bold"), cursor="hand2")
        del_label.bind("<Button-1>", lambda e: self.delete_goal(goal))
        canvas.create_window(15, 15, window=del_label)

        y_offset = 70
        for sg in goal.subgoals:
            var = tk.BooleanVar(value=sg.completed)
            cb = tk.Checkbutton(canvas, text=sg.name, variable=var, bg=self.current_theme["card_bg"], anchor="w")
            if not goal.done:
                cb.config(command=partial(self.toggle_subgoal_sg, sg, goal, var))
            else:
                cb.config(state="disabled")
            canvas.create_window(width/2, y_offset, window=cb)
            y_offset += sg_height

        if not goal.done:
            add_btn = tk.Button(canvas, text="Add Subgoal", command=lambda g=goal: self.add_subgoal_dialog(g))
            canvas.create_window(70, height-30, window=add_btn)

    # ---------- Toggle Subgoal ----------
    def toggle_subgoal_sg(self, sg, goal, var):
        sg.completed = var.get()
        goal.reward_coins()
        goal.update_progress()
        self.update_coins()
        self.save_users()
        self.display_goals()

    # ---------- Delete Goal ----------
    def delete_goal(self,g):
        if messagebox.askyesno("Delete Goal",f"Delete '{g.name}'?"):
            if g in self.current_user.goals: self.current_user.goals.remove(g)
            self.save_users()
            self.display_goals()

    # ---------- Coins & Theme ----------
    def total_coins(self): return sum(g.coins for g in self.current_user.goals)
    def update_coins(self): self.coin_label.config(text=f"Coins: {self.total_coins()}")
    def apply_theme(self): self.root.config(bg=self.current_theme["bg"]); self.display_goals()

    # ---------- Shop ----------
    def open_shop(self):
        shop = tk.Toplevel(self.root); shop.title("Theme Shop"); shop.grab_set()
        tk.Label(shop,text=f"Coins: {self.total_coins()}").pack(pady=5)
        for name,theme in THEMES.items():
            frame=tk.Frame(shop,padx=5,pady=5); frame.pack(fill="x",pady=2)
            tk.Label(frame,text=f"{name} - Cost: {theme['cost']}").pack(side="left")
            btn=tk.Button(frame,text="Apply/Unlock",command=lambda n=name,t=theme:self.apply_theme_shop(n,t)); btn.pack(side="right")

    def apply_theme_shop(self,name,theme):
        cost=theme["cost"]
        if cost>0 and self.total_coins()<cost: messagebox.showwarning("Not enough coins","You don't have enough coins to unlock this theme."); return
        if cost>0:
            remaining=self.total_coins()-cost
            for g in self.current_user.goals:
                if g.coins>remaining: g.coins=remaining; remaining=0
            self.update_coins()
        self.current_theme=theme; self.apply_theme(); self.save_users()

    # ---------- Data ----------
    def save_users(self):
        data={"users":[u.to_dict() for u in self.users],
              "last_user": self.current_user.username if self.current_user else None}
        with open(USERS_FILE,"w") as f: json.dump(data,f)
    def load_users(self):
        if os.path.exists(USERS_FILE):
            with open(USERS_FILE,"r") as f:
                data=json.load(f)
                self.users=[User.from_dict(u) for u in data.get("users",[])]
                last = data.get("last_user")
                if last:
                    for u in self.users:
                        if u.username == last:
                            self.current_user = u
                            self.root.after(100, self.display_goals)
                            break
    def clear_root(self):
        for widget in self.root.winfo_children(): widget.destroy()
    def sign_out(self):
        self.current_user=None
        self.save_users()
        self.login_window()

# ---------- Run ----------
root=tk.Tk()
app=GoalApp(root)
root.mainloop()
