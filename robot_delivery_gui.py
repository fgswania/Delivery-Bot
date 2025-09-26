import tkinter as tk
from tkinter import simpledialog, messagebox
import math
import copy

CELL_SIZE = 100
ROWS, COLS = 5, 5

class RobotDeliveryApp:
    def __init__(self, root):
        self.root = root
        self.root.title("📦 Robot Delivery System")
        self.root.configure(bg="#fdf6f0")

        self.mapping_mode = tk.StringVar(value="manual")
        self.state = self.init_state()

        # Canvas
        self.canvas = tk.Canvas(root, width=COLS*CELL_SIZE, height=ROWS*CELL_SIZE, bg="white")
        self.canvas.pack(pady=10)

        # Mapping mode
        frame = tk.Frame(root, bg="#fdf6f0")
        frame.pack()
        tk.Label(frame, text="Mapping Mode:", bg="#fdf6f0").pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(frame, text="Manual", variable=self.mapping_mode, value="manual", bg="#fdf6f0").pack(side=tk.LEFT)
        tk.Radiobutton(frame, text="Auto (Nearest)", variable=self.mapping_mode, value="auto", bg="#fdf6f0").pack(side=tk.LEFT)

        # Buttons
        btns = tk.Frame(root, bg="#fdf6f0")
        btns.pack(pady=10)
        tk.Button(btns, text="Set Inputs", command=self.set_inputs).pack(side=tk.LEFT, padx=10)
        tk.Button(btns, text="Start Delivery", command=self.run_planner).pack(side=tk.LEFT, padx=10)
        tk.Button(btns, text="Reset", command=self.reset).pack(side=tk.LEFT, padx=10)

        self.info = tk.Label(root, text="👈 Choose mode → Set Inputs → Start Delivery", bg="#fdf6f0", fg="gray")
        self.info.pack(pady=5)

        self.draw_grid()

    def init_state(self):
        return {
            "robot_pos": (0, 0),
            "packages": {},
            "delivery_zones": {},
            "robot_holding": None,
            "mapping": {}
        }

    def reset(self):
        self.state = self.init_state()
        self.draw_grid()
        self.info.config(text="Reset done. Set inputs again.")

    def draw_grid(self):
        self.canvas.delete("all")
        for r in range(ROWS):
            for c in range(COLS):
                x1, y1 = c*CELL_SIZE, r*CELL_SIZE
                x2, y2 = x1 + CELL_SIZE, y1 + CELL_SIZE
                self.canvas.create_rectangle(x1, y1, x2, y2, fill="white", outline="#ccc")

        # Draw delivery zones 📍
        for name, pos in self.state["delivery_zones"].items():
            self.draw_emoji(pos, "📍", name, "green")

        # Draw packages 📦
        for name, data in self.state["packages"].items():
            if not data["delivered"]:
                self.draw_emoji(data["location"], "🎁", name, "orange")

        # Draw robot 🤖
        self.draw_emoji(self.state["robot_pos"], "🛸", "", "blue")

    def draw_emoji(self, pos, emoji, label, color):
        x = pos[1]*CELL_SIZE + CELL_SIZE//2
        y = pos[0]*CELL_SIZE + CELL_SIZE//2
        self.canvas.create_text(x, y-10, text=emoji, font=("Georgia", 40))
        if label:
            self.canvas.create_text(x, y+20, text=label, font=("Georgia", 10, "bold"), fill=color)

    def set_inputs(self):
        try:
            self.state = self.init_state()

            rx, ry = map(int, simpledialog.askstring("Robot", "Enter robot start position (row,col):").split(','))
            self.state["robot_pos"] = (rx, ry)

            n = int(simpledialog.askstring("Packages", "How many packages?"))
            for _ in range(n):
                name = simpledialog.askstring("Package Name", "Enter package name:")
                r, c = map(int, simpledialog.askstring("Location", f"Location of {name} (row,col):").split(','))
                self.state["packages"][name] = {"location": (r, c), "delivered": False}

            m = int(simpledialog.askstring("Delivery Zones", "How many delivery zones?"))
            for _ in range(m):
                name = simpledialog.askstring("Zone Name", "Enter zone name:")
                r, c = map(int, simpledialog.askstring("Zone Location", f"Location of {name} (row,col):").split(','))
                self.state["delivery_zones"][name] = (r, c)

            if self.mapping_mode.get() == "manual":
                for pkg in self.state["packages"]:
                    zone = simpledialog.askstring("Assign", f"Which zone should '{pkg}' go to?")
                    self.state["mapping"][pkg] = zone
            else:
                for pkg, data in self.state["packages"].items():
                    nearest = min(self.state["delivery_zones"], key=lambda z: self.distance(data["location"], self.state["delivery_zones"][z]))
                    self.state["mapping"][pkg] = nearest

            self.draw_grid()
        except:
            messagebox.showerror("Error", "Invalid input!")

    def distance(self, a, b):
        return math.hypot(a[0]-b[0], a[1]-b[1])

    def run_planner(self):
        plan = self.bfs(copy.deepcopy(self.state))
        if not plan:
            messagebox.showinfo("Result", "No path found.")
            return
        self.animate(plan)

    def bfs(self, init):
        from collections import deque
        visited = set()
        queue = deque([(init, [])])

        def serialize(state):
            return (
                state["robot_pos"],
                tuple(sorted((k, v["location"], v["delivered"]) for k, v in state["packages"].items())),
                state["robot_holding"]
            )

        while queue:
            state, plan = queue.popleft()
            key = serialize(state)
            if key in visited:
                continue
            visited.add(key)

            if all(pkg["delivered"] for pkg in state["packages"].values()):
                return plan

            for action, new_state in self.get_actions(state):
                queue.append((new_state, plan + [action]))

        return None

    def get_actions(self, state):
        actions = []
        r, c = state["robot_pos"]
        for dr, dc in [(-1,0), (1,0), (0,-1), (0,1)]:
            nr, nc = r+dr, c+dc
            if 0 <= nr < ROWS and 0 <= nc < COLS:
                new_state = copy.deepcopy(state)
                new_state["robot_pos"] = (nr, nc)
                actions.append((f"MOVE {nr},{nc}", new_state))

        for name, data in state["packages"].items():
            if not data["delivered"] and data["location"] == state["robot_pos"] and not state["robot_holding"]:
                new_state = copy.deepcopy(state)
                new_state["robot_holding"] = name
                actions.append((f"PICK {name}", new_state))

        if state["robot_holding"]:
            pkg = state["robot_holding"]
            zone = self.state["mapping"][pkg]
            if state["robot_pos"] == self.state["delivery_zones"][zone]:
                new_state = copy.deepcopy(state)
                new_state["packages"][pkg]["delivered"] = True
                new_state["robot_holding"] = None
                actions.append((f"DROP {pkg}", new_state))

        return actions

    def animate(self, plan, i=0):
        if i >= len(plan):
            messagebox.showinfo("Done", "✅ All deliveries completed!")
            self.info.config(text="✅ Delivery Complete.")
            return
        action = plan[i]
        self.execute(action)
        self.draw_grid()
        self.info.config(text=f"🛠️ {action}")
        self.root.after(500, lambda: self.animate(plan, i+1))

    def execute(self, action):
        if action.startswith("MOVE"):
            _, pos = action.split()
            self.state["robot_pos"] = tuple(map(int, pos.split(',')))
        elif action.startswith("PICK"):
            _, pkg = action.split()
            self.state["robot_holding"] = pkg
        elif action.startswith("DROP"):
            pkg = self.state["robot_holding"]
            self.state["packages"][pkg]["delivered"] = True
            self.state["robot_holding"] = None

if __name__ == "__main__":
    root = tk.Tk()
    app = RobotDeliveryApp(root)
    root.mainloop()
