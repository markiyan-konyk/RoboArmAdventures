"""Proximal policy optimisation (Schulman et al., 2017), in one file."""
import time

import torch
from torch import nn

from network import mlp


class Agent(nn.Module):
    """The policy sees what the real arm can know. The critic, used only in training, sees everything."""

    def __init__(self, seen, everything, actions, hidden=(128, 128)):
        super().__init__()
        self.policy = mlp(seen, actions, hidden, 0.01)
        self.critic = mlp(everything, 1, hidden)
        self.log_std = nn.Parameter(torch.full((actions,), -0.7))

    def distribution(self, seen):
        return torch.distributions.Normal(self.policy(seen), self.log_std.clamp(-3, 0.5).exp())

    def value(self, everything):
        return self.critic(everything).squeeze(-1)


def train(env, agent, minutes, report, horizon=16, epochs=3, batches=4, gamma=0.97, trace=0.95, clip=0.2,
          target_kl=0.012, rate=1e-3, curiosity=0.003):
    optimiser = torch.optim.Adam(agent.parameters(), lr=rate)
    seen, everything = env.reset()
    start, step = time.time(), 0
    while time.time() - start < 60 * minutes:
        env.progress = (time.time() - start) / (60 * minutes)
        S, E, A, L, R, D, V = [], [], [], [], [], [], []
        with torch.no_grad():
            for _ in range(horizon):
                agent.policy[0].update(seen)
                agent.critic[0].update(everything)
                chance = agent.distribution(seen)
                action = chance.sample()
                S.append(seen), E.append(everything), A.append(action)
                L.append(chance.log_prob(action).sum(-1)), V.append(agent.value(everything))
                seen, everything, reward, done = env.step(action)
                R.append(reward), D.append(done)
            V.append(agent.value(everything))
            advantage, A_hat = 0, []
            for t in reversed(range(horizon)):
                delta = R[t] + gamma * V[t + 1] * ~D[t] - V[t]
                advantage = delta + gamma * trace * advantage * ~D[t]
                A_hat.append(advantage)
            A_hat = torch.cat(A_hat[::-1])
            S, E, A, L, V = (torch.cat(x) for x in (S, E, A, L, V[:-1]))
            returns = A_hat + V
            A_hat = (A_hat - A_hat.mean()) / (A_hat.std() + 1e-8)

        kls = []
        for _ in range(epochs):
            for i in torch.randperm(len(S)).chunk(batches):
                chance = agent.distribution(S[i])
                log = chance.log_prob(A[i]).sum(-1)
                ratio = (log - L[i]).exp()
                policy_loss = -torch.min(ratio * A_hat[i], ratio.clamp(1 - clip, 1 + clip) * A_hat[i]).mean()
                value_loss = nn.functional.smooth_l1_loss(agent.value(E[i]), returns[i])
                loss = policy_loss + value_loss - curiosity * chance.entropy().sum(-1).mean()
                optimiser.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(agent.parameters(), 1.0)
                optimiser.step()
                kls.append((ratio - 1 - (log - L[i])).mean().item())

        # Learns faster while the policy moves slowly, and the other way round.
        kl, group = sum(kls) / len(kls), optimiser.param_groups[0]
        if kl < target_kl / 2:
            group["lr"] = min(1e-3, group["lr"] * 1.5)
        elif kl > target_kl * 2:
            group["lr"] = max(1e-5, group["lr"] / 1.5)
        step += len(S)
        report(step, time.time() - start, agent, torch.stack(R).mean().item())
