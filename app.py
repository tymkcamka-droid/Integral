
import streamlit as st
import ast
import operator
import numpy as np
import matplotlib.pyplot as plt

# ==============================
# НАСТРОЙКИ
# ==============================

st.set_page_config(
    page_title="Integral Studio",
    page_icon="∫",
    layout="wide"
)

BG = "#111827"
PANEL = "#1F2937"
ACCENT = "#60A5FA"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"
GREEN = "#34D399"
PINK = "#F472B6"
GRID = "#374151"

st.markdown("""
<style>
.stApp {
    background: #111827;
    color: #F3F4F6;
}
[data-testid="stHeader"] {
    background: transparent;
}
[data-testid="stSidebar"] {
    background: #1F2937;
}
.block-container {
    padding-top: 2rem;
    max-width: 1250px;
}
h1, h2, h3, p, label {
    color: #F3F4F6 !important;
}
.stTextInput input, .stNumberInput input {
    background: #273449;
    color: white;
    border-radius: 9px;
}
.stButton button {
    background: #60A5FA;
    color: #111827;
    border: none;
    border-radius: 9px;
    font-weight: bold;
    min-height: 45px;
}
.stButton button:hover {
    background: #3B82F6;
    color: white;
}
.result-card {
    background: #273449;
    padding: 22px;
    border-radius: 12px;
    border-left: 4px solid #34D399;
}
.result-value {
    color: #34D399;
    font-size: 27px;
    font-weight: bold;
    overflow-wrap: anywhere;
}
.small-muted {
    color: #9CA3AF;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)


# ==============================
# МАТЕМАТИКА
# ==============================

FUNCTIONS = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "exp": np.exp,
    "log": np.log,
    "ln": np.log,
    "sqrt": np.sqrt,
    "abs": np.abs
}

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg
}


def safe_function(expression):
    tree = ast.parse(expression, mode="eval")

    def evaluate(node, x):
        if isinstance(node, ast.Expression):
            return evaluate(node.body, x)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Недопустимая константа")

        if isinstance(node, ast.Name):
            names = {"x": x, "pi": np.pi, "e": np.e}
            if node.id in names:
                return names[node.id]
            raise ValueError(f"Неизвестное имя: {node.id}")

        if isinstance(node, ast.BinOp):
            operation = OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("Недопустимая операция")
            return operation(
                evaluate(node.left, x),
                evaluate(node.right, x)
            )

        if isinstance(node, ast.UnaryOp):
            operation = UNARY_OPERATORS.get(type(node.op))
            if operation is None:
                raise ValueError("Недопустимая операция")
            return operation(evaluate(node.operand, x))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Недопустимый вызов функции")

            function = FUNCTIONS.get(node.func.id)
            if function is None:
                raise ValueError("Неизвестная функция")

            if node.keywords:
                raise ValueError("Именованные аргументы не поддерживаются")

            return function(*[
                evaluate(arg, x) for arg in node.args
            ])

        raise ValueError("Недопустимое выражение")

    return lambda x: evaluate(tree, x)


def trapezoidal_rule(f, a, b, n):
    h = (b - a) / n
    x = np.linspace(a, b, n + 1)
    y = f(x)

    if not np.all(np.isfinite(y)):
        raise ValueError(
            "Функция содержит недопустимые значения на отрезке"
        )

    result = h * (
        0.5 * y[0] +
        np.sum(y[1:-1]) +
        0.5 * y[-1]
    )

    return float(result), x, y


# ==============================
# ЗАГОЛОВОК
# ==============================

st.markdown(
    f"<p style='color:{ACCENT};font-weight:bold;letter-spacing:3px;'>"
    "∫ INTEGRAL STUDIO</p>",
    unsafe_allow_html=True
)

st.title("Вычисление интегралов")
st.markdown(
    "<p style='color:#9CA3AF'>"
    "Численное интегрирование методом трапеций"
    "</p>",
    unsafe_allow_html=True
)

st.divider()


# ==============================
# ИНТЕРФЕЙС
# ==============================

left, right = st.columns([1, 1.8], gap="large")

with left:
    st.subheader("⚙️ Параметры")

    expression = st.text_input(
        "Функция f(x)",
        value="x**2",
        help="Примеры: x**2, sin(x), exp(-x)"
    )

    st.caption("Поддерживаются: sin, cos, tan, exp, log, ln, sqrt, abs")

    a = st.number_input("Нижний предел a", value=0.0)
    b = st.number_input("Верхний предел b", value=1.0)

    n = st.number_input(
        "Количество разбиений n",
        min_value=1,
        max_value=2000,
        value=20,
        step=1
    )

    calculate = st.button(
        "ВЫЧИСЛИТЬ  →",
        use_container_width=True
    )

with right:
    st.subheader("📈 График функции")

    if "calculation" not in st.session_state:
        st.session_state.calculation = None

    if calculate:
        try:
            if not expression.strip():
                raise ValueError("Введите функцию")

            if not np.isfinite(a) or not np.isfinite(b):
                raise ValueError("Пределы должны быть конечными числами")

            if a >= b:
                raise ValueError(
                    "Нижний предел должен быть меньше верхнего"
                )

            f = safe_function(expression)

            with np.errstate(all="ignore"):
                result, x_nodes, y_nodes = trapezoidal_rule(
                    f, a, b, int(n)
                )

                if not np.isfinite(result):
                    raise ValueError(
                        "Не удалось получить конечный результат"
                    )

                x_smooth = np.linspace(a, b, 500)
                y_smooth = f(x_smooth)

                if not np.all(np.isfinite(y_smooth)):
                    raise ValueError(
                        "Невозможно построить график этой функции"
                    )

            st.session_state.calculation = {
                "result": result,
                "x": x_nodes,
                "y": y_nodes,
                "xs": x_smooth,
                "ys": y_smooth,
                "a": a,
                "b": b,
                "n": int(n),
                "expression": expression
            }

            st.session_state.error = None

        except Exception as error:
            st.session_state.error = str(error)
            st.session_state.calculation = None

    if st.session_state.get("error"):
        st.error(st.session_state.error)

    data = st.session_state.calculation

    if data:
        fig, ax = plt.subplots(figsize=(8, 5))
        fig.patch.set_facecolor(PANEL)
        ax.set_facecolor("#172033")

        x_nodes = data["x"]
        y_nodes = data["y"]

        for i in range(len(x_nodes) - 1):
            ax.fill(
                [x_nodes[i], x_nodes[i],
                 x_nodes[i + 1], x_nodes[i + 1]],
                [0, y_nodes[i], y_nodes[i + 1], 0],
                color=PINK,
                alpha=0.25,
                edgecolor=PINK,
                linewidth=0.7
            )

        ax.plot(
            data["xs"], data["ys"],
            color=ACCENT,
            linewidth=2.5,
            label="f(x)"
        )

        ax.plot(
            x_nodes, y_nodes,
            "o",
            color="#FBBF24",
            markersize=4,
            label="Узлы"
        )

        ax.axhline(0, color=MUTED, linewidth=0.8)

        ax.set_title(
            "Метод трапеций",
            color=TEXT,
            fontsize=13,
            pad=15
        )

        ax.set_xlabel("x", color=MUTED)
        ax.set_ylabel("f(x)", color=MUTED)
        ax.tick_params(colors=MUTED)

        ax.grid(
            True,
            color=GRID,
            linestyle="--",
            alpha=0.6
        )

        ax.legend(
            facecolor=PANEL,
            edgecolor=GRID,
            labelcolor=TEXT
        )

        for spine in ax.spines.values():
            spine.set_color(GRID)

        fig.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    else:
        st.info("Введите параметры слева и нажмите «Вычислить».")


# ==============================
# РЕЗУЛЬТАТ
# ==============================

if st.session_state.calculation:
    data = st.session_state.calculation

    st.divider()
    st.subheader("📊 Результат вычисления")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.metric("Приближённый интеграл", f"{data['result']:.10f}")

    with c2:
        st.metric("Количество разбиений", data["n"])

    with c3:
        st.metric(
            "Шаг h",
            f"{(data['b'] - data['a']) / data['n']:.6f}"
        )

    st.markdown(
        f"""
        <div class="result-card">
            <div class="small-muted">Вычисленное значение интеграла</div>
            <div class="result-value">{data['result']:.10f}</div>
            <div class="small-muted">
                Функция: {data['expression']} |
                Отрезок: [{data['a']}; {data['b']}]
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

st.divider()

st.markdown(
    "<p style='text-align:center;color:#9CA3AF;font-size:12px;'>"
    "INTEGRAL STUDIO • NUMERICAL METHODS • МЕТОД ТРАПЕЦИЙ"
    "</p>",
    unsafe_allow_html=True
)
