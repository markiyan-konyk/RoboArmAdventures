"""Compares the learned policy with textbook ways to reach a point in a picture: python adapt_test.py"""
from pathlib import Path

import torch

from adapt import AXES, HIGHEST, LOWEST, REST, SPEED, STEPS, Bodies, Policy

BROKEN = {"nothing": dict(crooked=0, stretch=0, dead=(1.0, 0, 0)),
          "crooked horns, up to 15°": dict(crooked=15, stretch=0, dead=(1.0, 0, 0)),
          "bones up to 35% longer": dict(crooked=0, stretch=0.35, dead=(1.0, 0, 0)),
          "one dead servo": dict(crooked=0, stretch=0, dead=(0, 1.0, 0), later=0),
          "two dead servos": dict(crooked=0, stretch=0, dead=(0, 0, 1.0), later=0),
          "all of it": dict(crooked=15, stretch=0.35, dead=(0, 0.5, 0.5))}


def jacobian(bodies, q):
    """How the hand moves in the picture when each joint moves a little."""
    middle = bodies.picture(bodies.tip(q))
    return torch.stack([(bodies.picture(bodies.tip(q + 1e-3 * torch.eye(6)[j])) - middle) / 1e-3 for j in range(6)], 2)


def pull(j, error, damping=0.05):
    """The smallest move of the joints that brings the hand closer."""
    return (j.mT @ torch.linalg.solve(j @ j.mT + damping**2 * torch.eye(2), error[..., None]))[..., 0]


class Blueprint:
    """Inverse kinematics. Knows the arm as it was designed and where the webcam is. Never looks."""

    def __init__(self, bodies):
        self.arm = bodies.healthy()

    def __call__(self, seen, goal, command, action):
        q = command
        for _ in range(4):
            q = q + pull(jacobian(self.arm, q), goal - self.arm.picture(self.arm.tip(q)))
        return (q - command) / SPEED


class Servoing(Blueprint):
    """Visual servoing. Knows the same, and looks."""

    def __call__(self, seen, goal, command, action):
        return 0.25 * pull(jacobian(self.arm, command), goal - seen) / SPEED


class LeastSquares:
    """Visual servoing without a blueprint: wiggles every joint, then keeps fitting what each of them does."""

    def __init__(self, bodies):
        self.moves = [torch.zeros(bodies.count, 6)] * 4
        self.moved, self.changed = torch.zeros(bodies.count, 6, 6) + 1e-3 * torch.eye(6), torch.zeros(bodies.count, 2, 6)
        self.last, self.step = None, 0

    def __call__(self, seen, goal, command, action):
        if self.last is not None:
            move = SPEED * self.moves[-3]  # what shows up in the picture now was asked for a while ago
            self.moved = 0.9 * self.moved + move[:, :, None] * move[:, None] + 1e-5 * torch.eye(6)
            self.changed = 0.9 * self.changed + (seen - self.last)[:, :, None] * move[:, None]
        self.last, self.step = seen, self.step + 1
        if self.step <= 6:
            action = 0.8 * torch.eye(6)[self.step - 1].expand(len(seen), 6)
        else:
            action = 0.2 * pull(torch.linalg.solve(self.moved, self.changed.mT).mT, goal - seen) / SPEED
        self.moves.append(action.clamp(-1, 1))
        return action


class Learned:
    def __init__(self, file, memory=True):
        self.policy = Policy(memory)
        self.policy.load_state_dict(torch.load(file))

    def __call__(self, bodies):
        self.state, self.step = torch.zeros(bodies.count, 64), 0
        return self.act

    def act(self, seen, goal, command, action):
        x = torch.cat([seen, goal, goal - seen, command - REST, action, torch.full((len(seen), 1), self.step / STEPS)], 1)
        self.step += 1
        action, self.state = self.policy(x, self.state)
        return action


@torch.no_grad()
def reach(controller, bodies, steps=84, noise=0.01):
    """How far the hand is from the goal at every step, in millimetres."""
    n = bodies.count
    controller = controller(bodies)
    command, q, action = bodies.home.clone(), bodies.home.clone(), torch.zeros(n, 6)
    goal = bodies.goal(q, bodies.alive == 0)
    past, distance = [bodies.picture(bodies.tip(q))] * 4, []
    for t in range(steps):
        seen = torch.stack(past[-4:])[3 - bodies.lag, torch.arange(n)] + noise * torch.randn(n, 2)
        action = controller(seen, goal, command, action).clamp(-1, 1)
        command = (command + SPEED * action).clamp(LOWEST, HIGHEST)
        q = torch.where(t < bodies.alive, q + 0.7 * (command - q), q)
        tip = bodies.tip(q)
        past.append(bodies.picture(tip))
        distance.append(1000 * (tip - bodies.eye).norm(dim=1) / bodies.focal * (past[-1] - goal).norm(dim=1))
    return torch.stack(distance)


def main():
    folder = Path(__file__).parents[1] / "policies"
    controllers = {"IK": Blueprint, "servoing": Servoing, "least squares": LeastSquares, "learned": Learned(folder / "adapt.pt")}
    if (folder / "adapt_blind.pt").exists():
        controllers["no memory"] = Learned(folder / "adapt_blind.pt", memory=False)
    print("arms that are within 10 mm of the goal after 2 and 5 seconds\n")
    print(f"{'what is broken':28s}" + "".join(f"{name:>15s}" for name in controllers))
    for what, broken in BROKEN.items():
        line = f"{what:28s}"
        for controller in controllers.values():
            torch.manual_seed(1)
            there = (reach(controller, Bodies(1000, **broken)) < 10).float().mean(1)
            line += f"{there[33]:8.0%} {there[83]:5.0%} "
        print(line)


if __name__ == "__main__":
    main()
