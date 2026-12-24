"""Small neural networks, and the file format src/network.h reads."""
import numpy as np
import torch
from torch import nn


class Scale(nn.Module):
    """x -> (x - mean) / spread, with numbers that aren't trained."""

    def __init__(self, size):
        super().__init__()
        self.register_buffer("mean", torch.zeros(size))
        self.register_buffer("spread", torch.ones(size))
        self.register_buffer("count", torch.tensor(1e-4))

    def update(self, x):
        """Keeps the mean and spread of everything it has seen."""
        n, total = len(x), self.count + len(x)
        delta, var = x.mean(0) - self.mean, self.spread**2
        self.spread = (var + (n / total) * (x.var(0, unbiased=False) - var + delta**2 * self.count / total)).clamp_min(1e-6).sqrt()
        self.mean = self.mean + delta * n / total
        self.count = total

    def forward(self, x):
        return ((x - self.mean) / self.spread).clamp(-10, 10)


def mlp(inputs, outputs, hidden, last_gain=1.0):
    layers = [Scale(inputs)]
    for size in hidden:
        layers += [nn.Linear(inputs, size), nn.ELU()]
        nn.init.orthogonal_(layers[-2].weight, 2**0.5)
        nn.init.zeros_(layers[-2].bias)
        inputs = size
    layers.append(nn.Linear(inputs, outputs))
    nn.init.orthogonal_(layers[-1].weight, last_gain)
    nn.init.zeros_(layers[-1].bias)
    return nn.Sequential(*layers)


def save(network, path, extra=()):
    """Writes the linear layers, with the scaling in the first one, and any extra numbers."""
    layers = [(l.weight.detach().numpy().astype(float), l.bias.detach().numpy().astype(float)) for l in network if isinstance(l, nn.Linear)]
    w, b = layers[0]
    layers[0] = w / network[0].spread.numpy(), b - w @ (network[0].mean / network[0].spread).numpy()
    with open(path, "wb") as file:
        np.array([len(layers), layers[0][0].shape[1]] + [len(b) for _, b in layers], "<i4").tofile(file)
        for w, b in layers:
            np.concatenate([w.ravel(), b]).astype("<f4").tofile(file)
        np.array([len(extra)], "<i4").tofile(file)
        np.array(extra, "<f4").tofile(file)


def save_recurrent(first, cell, last, path):
    """Writes a linear layer, a GRU cell and another linear layer."""
    with open(path, "wb") as file:
        np.array([first.in_features, cell.hidden_size, last.out_features], "<i4").tofile(file)
        for x in (first.weight, first.bias, cell.weight_ih, cell.bias_ih, cell.weight_hh, cell.bias_hh, last.weight, last.bias):
            x.detach().numpy().astype("<f4").tofile(file)
