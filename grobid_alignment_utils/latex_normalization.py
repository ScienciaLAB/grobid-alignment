"""Inline-LaTeX to plain-Unicode normalisation.

MinerU emits inline math as spaced-out LaTeX inside plain text blocks, e.g.
"$5 0 \\%$" for "50%", "$\\alpha _ { 2 }$" for "α2", "$T _ { c }$" for "Tc",
and Springer JATS wraps formulas in <tex-math> with a full LaTeX preamble.
The evaluation compares plain text, so both are mapped to the same convention
before scoring; otherwise raw markup mismatches the reference character by
character and unfairly depresses every text metric.
"""

import re

_GREEK = {
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\epsilon": "ε",
    r"\varepsilon": "ε",
    r"\zeta": "ζ",
    r"\eta": "η",
    r"\theta": "θ",
    r"\vartheta": "θ",
    r"\iota": "ι",
    r"\kappa": "κ",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\nu": "ν",
    r"\xi": "ξ",
    r"\pi": "π",
    r"\rho": "ρ",
    r"\sigma": "σ",
    r"\tau": "τ",
    r"\upsilon": "υ",
    r"\phi": "φ",
    r"\varphi": "φ",
    r"\chi": "χ",
    r"\psi": "ψ",
    r"\omega": "ω",
    r"\Gamma": "Γ",
    r"\Delta": "Δ",
    r"\Theta": "Θ",
    r"\Lambda": "Λ",
    r"\Xi": "Ξ",
    r"\Pi": "Π",
    r"\Sigma": "Σ",
    r"\Phi": "Φ",
    r"\Psi": "Ψ",
    r"\Omega": "Ω",
}
_SYM = {
    r"\%": "%",
    r"\times": "×",
    r"\div": "÷",
    r"\pm": "±",
    r"\mp": "∓",
    r"\leq": "≤",
    r"\le": "≤",
    r"\geq": "≥",
    r"\ge": "≥",
    r"\neq": "≠",
    r"\approx": "≈",
    r"\sim": "~",
    r"\propto": "∝",
    r"\cdot": "·",
    r"\circ": "°",
    r"\deg": "°",
    r"\prime": "′",
    r"\infty": "∞",
    r"\rightarrow": "→",
    r"\to": "→",
    r"\leftarrow": "←",
    r"\ldots": "…",
    r"\cdots": "…",
    r"\bullet": "•",
    r"\ast": "*",
}
# Longest command names first so e.g. \varepsilon wins over \epsilon.
_TOKENS = sorted({**_GREEK, **_SYM}.items(), key=lambda kv: -len(kv[0]))
_WRAPPERS = re.compile(
    r"\\(?:mathrm|mathbf|mathit|mathsf|mathtt|mathcal|mathbb|mathfrak"
    r"|boldsymbol|operatorname|text|textrm|textbf|rm|bf|it)\b"
)
_FRAC = re.compile(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
_OVER = re.compile(r"\{([^{}]*)\\over\b([^{}]*)\}")  # TeX {a \over b}
_SPACING = re.compile(r"\\quad|\\qquad|\\,|\\;|\\:|\\!|\\ |~|\\left|\\right")
_CMD = re.compile(r"\\[a-zA-Z]+")
_MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$", re.DOTALL)


def _normalize_span(body: str) -> str:
    """Turn one inner LaTeX math string into plain Unicode text."""
    s = _SPACING.sub("", body)  # first, so \left/\right never match \le
    for cmd, rep in _TOKENS:
        s = s.replace(cmd, rep)
    s = _WRAPPERS.sub("", s)
    s = _FRAC.sub(r"\1/\2", s)
    s = _OVER.sub(r"\1/\2", s)
    s = s.replace(r"\over", "/")
    s = _CMD.sub("", s)  # drop any remaining commands, keep their braced args
    # flatten braces, sub/superscript markers, stray backslashes
    for ch in ("{", "}", "^", "_", "\\"):
        s = s.replace(ch, "")
    # MinerU space-separates every atom inside math; collapse those spaces
    return re.sub(r"\s+", "", s)


def normalize_latex(text: str) -> str:
    """Replace every ``$...$`` / ``$$...$$`` span with its plain-text rendering."""
    if "$" not in text:
        return text

    def repl(m: "re.Match") -> str:
        return _normalize_span(m.group(1) if m.group(1) is not None else m.group(2))

    return _MATH.sub(repl, text)


_PREAMBLE = re.compile(r"\\documentclass.*?\\begin\{document\}", re.DOTALL)
_END_DOC = re.compile(r"\\end\{document\}")


def tex_math_to_text(tex: str) -> str:
    """Render a JATS <tex-math> payload (preamble + $$...$$) as plain text."""
    body = _END_DOC.sub("", _PREAMBLE.sub("", tex)).strip()
    if "$" not in body:
        body = f"${body}$"
    return normalize_latex(body)
