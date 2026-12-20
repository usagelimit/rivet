"""Play a local Box Arena round against Rivet. No network and no global keys."""
import argparse
import time
from dataclasses import dataclass, field

from .arena import step
from .model import Action, DT, HALF_X, HALF_Y, GOAL_HALF_WIDTH
from .runner import initial
from .policy import decision, chase


@dataclass
class Keys:
    pressed: set[str] = field(default_factory=set)

    def set(self, key: str, down: bool):
        if down:
            self.pressed.add(key.lower())
        else:
            self.pressed.discard(key.lower())

    def clear(self):
        self.pressed.clear()

    def action(self, grounded: bool) -> Action:
        p = self.pressed
        w, s = bool({"w", "up"} & p), bool({"s", "down"} & p)
        a, d = bool({"a", "left"} & p), bool({"d", "right"} & p)
        throttle = int(w)-int(s)
        steer = int(a)-int(d)
        return Action(
            throttle=throttle, steer=steer, pitch=-throttle if not grounded else 0,
            yaw=steer if not grounded else 0, roll=int("e" in p)-int("q" in p),
            jump="space" in p, boost=bool({"shift_l", "shift_r"} & p),
            handbrake=bool({"control_l", "control_r"} & p),
        )


def screen_position(x, y, width, height):
    scale=min((width-34)/(2*HALF_X), (height-34)/(2*HALF_Y))
    return width/2+x*scale, height/2-y*scale


class Practice:
    def __init__(self, root, tk, seed, opponent):
        self.root, self.seed, self.opponent = root, seed, opponent
        self.keys = Keys()
        self.state = initial("kickoff", seed)
        self.timer = 0.0
        self.last = time.perf_counter()
        self.rounds = [0,0]
        self.finished = False
        self.closed = False
        root.title("Rivet | Offline Box Arena")
        root.geometry("970x775")
        root.minsize(620,490)
        root.configure(bg="#151720")
        tk.Label(root,text="RIVET  /  BOX ARENA",bg="#151720",fg="#ffa56c",
                 font=("TkDefaultFont",17,"bold")).pack(anchor="w",padx=18,pady=(14,2))
        tk.Label(root,text="OFFLINE PRACTICE · simplified physics · you: blue",
                 bg="#151720",fg="#c7c9d3").pack(anchor="w",padx=19)
        self.canvas=tk.Canvas(root,width=928,height=625,background="#11151b",
                             highlightbackground="#474d63",highlightthickness=1)
        self.canvas.pack(fill="both",expand=True,padx=17,pady=12)
        self.status=tk.Label(root,background="#151720",foreground="#fff4e7",
                            anchor="w",font=("TkDefaultFont",11,"bold"))
        self.status.pack(fill="x",padx=18)
        tk.Label(root,text="WASD / arrows · Space jump · Shift boost · Ctrl handbrake · Q/E air roll · R restart · Esc close",
                 anchor="w",bg="#151720",fg="#c7c9d3").pack(fill="x",padx=18,pady=(2,11))
        root.bind("<KeyPress>", self.press)
        root.bind("<KeyRelease>", lambda e:self.keys.set(e.keysym,False))
        root.bind("<FocusOut>", lambda _:self.keys.clear())
        root.protocol("WM_DELETE_WINDOW",self.close)

    def press(self, e):
        key=e.keysym.lower()
        if key=="escape":
            self.close()
        elif key=="r":
            if key not in self.keys.pressed:
                self.state=initial("kickoff",self.seed)
                self.finished=False
                self.keys.clear()
        self.keys.set(key,True)

    def close(self):
        if not self.closed:
            self.closed=True
            self.root.destroy()

    def paint(self):
        from math import cos, sin
        view=self.canvas;view.delete("dynamic")
        w,h=max(view.winfo_width(),40),max(view.winfo_height(),40)
        def spans(x,y,dx,dy):
            a,b=screen_position(x,y,w,h)
            c,d=screen_position(dx,dy,w,h)
            return a,b,c,d
        view.create_rectangle(*spans(-HALF_X,HALF_Y,HALF_X,-HALF_Y),fill="#1a3235",outline="#547373",tags="dynamic")
        view.create_line(*spans(-HALF_X,0,HALF_X,0),fill="#547373",width=2,tags="dynamic")
        view.create_oval(*spans(-720,720,720,-720),outline="#547373",width=2,tags="dynamic")
        view.create_rectangle(*spans(-GOAL_HALF_WIDTH,HALF_Y+240,GOAL_HALF_WIDTH,HALF_Y),fill="#a86540",outline="",tags="dynamic")
        view.create_rectangle(*spans(-GOAL_HALF_WIDTH,-HALF_Y,GOAL_HALF_WIDTH,-HALF_Y-240),fill="#4768a6",outline="",tags="dynamic")
        for i,c in enumerate(self.state.cars):
            x,y=screen_position(c.p.x,c.p.y,w,h)
            ux,uy=cos(c.yaw),-sin(c.yaw)
            lx,ly=-uy,ux
            length=18*max(.35,abs(cos(c.pitch)))
            width=9*max(.35,abs(cos(c.roll)))
            points=[]
            for fwd,side in [(length,0),(-length*.78,width),(-length*.62,0),(-length*.78,-width)]:
                points.extend([x+ux*fwd+lx*side,y+uy*fwd+ly*side])
            view.create_polygon(*points,fill="#93b3ff" if i==0 else "#ffa26c",outline="#211c2e",width=1,tags="dynamic")
        ball=self.state.ball.p
        x,y=screen_position(ball.x,ball.y,w,h)
        radius=7+min(max(ball.z-91,0),1100)/140
        view.create_oval(x-radius,y-radius,x+radius,y+radius,fill="#fff1bf",outline="#463b27",tags="dynamic")
        hint=("Blue scores!" if self.state.score[0] else "Rivet scores!")+"  ·  Press R for another round" if self.finished else "First goal wins the round"
        self.status.configure(text=f"Rounds  {self.rounds[0]}  :  {self.rounds[1]}    ·    Blue boost {round(self.state.cars[0].boost):3d}    ·    {hint}")

    def next(self):
        if self.closed:
            return
        now=time.perf_counter()
        self.timer+=min(.06,now-self.last)
        self.last=now
        while self.timer>=DT:
            self.timer-=DT
            if not self.finished:
                human=self.keys.action(self.state.cars[0].grounded)
                other=decision(self.state,1) if self.opponent=="rivet" else chase(self.state,1,boost=True)
                self.state,_=step(self.state,(human,other))
                if self.state.done:
                    self.rounds=[old+out for old,out in zip(self.rounds,self.state.score)]
                    self.finished=True
        self.paint()
        self.root.after(16,self.next)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=4)
    p.add_argument("--opponent",choices=("rivet","chase-boost"),default="rivet")
    a=p.parse_args()
    try:
        import tkinter as tk
        root=tk.Tk()
    except (ImportError, RuntimeError) as e:
        p.exit(1,f"Local GUI unavailable: {e}. The trace CLI works without Tk.\n")
    except Exception as e:
        if e.__class__.__name__ != "TclError":
            raise
        p.exit(1,f"Local GUI unavailable: {e}. The trace CLI works without a display.\n")
    app=Practice(root,tk,a.seed,a.opponent)
    app.next()
    root.mainloop()


if __name__=="__main__":
    main()
