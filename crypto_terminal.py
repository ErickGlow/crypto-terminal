
import asyncio
import aiohttp
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from dash import Dash, html, dcc, Output, Input
import dash_bootstrap_components as dbc

SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT"]
TIMEFRAMES = ["1m", "5m", "15m", "1h", "4h", "1d"]
LIMIT = 150  # количество свечей

# --- Получение данных с Binance ---
async def fetch_klines(session, symbol, interval):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={LIMIT}"
    async with session.get(url) as resp:
        data = await resp.json()
        df = pd.DataFrame(data, columns=[
            "Open time", "Open", "High", "Low", "Close", "Volume",
            "Close time", "Quote asset volume", "Number of trades",
            "Taker buy base", "Taker buy quote", "Ignore"
        ])
        df["Open time"] = pd.to_datetime(df["Open time"], unit="ms")
        df = df.astype({
            "Open": float,
            "High": float,
            "Low": float,
            "Close": float
        })
        return symbol, df

async def get_all_data(interval):
    async with aiohttp.ClientSession() as session:
        tasks = [fetch_klines(session, s, interval) for s in SYMBOLS]
        results = await asyncio.gather(*tasks)
    return dict(results)

def build_figure(data_dict):
    fig = make_subplots(rows=2, cols=2, subplot_titles=SYMBOLS)
    pos = [(1,1), (1,2), (2,1), (2,2)]

    for (symbol, df), (r, c) in zip(data_dict.items(), pos):
        last_price = df["Close"].iloc[-1]
        fig.add_trace(
            go.Candlestick(
                x=df["Open time"],
                open=df["Open"],
                high=df["High"],
                low=df["Low"],
                close=df["Close"],
                name=symbol,
                showlegend=False
            ), row=r, col=c
        )

        # линия текущей цены
        fig.add_hline(
            y=last_price, 
            line_dash="dot", 
            line_color="white", 
            row=r, col=c
        )

        # белый прямоугольник с ценой
        fig.add_annotation(
            x=df["Open time"].iloc[-1],
            y=last_price,
            text=f"{last_price:.4f}",
            showarrow=False,
            font=dict(color="black", size=12),
            bgcolor="white",
            bordercolor="white",
            borderpad=4,
            xanchor="left",
            row=r, col=c
        )

    fig.update_layout(
        template="plotly_dark",
        height=900,
        margin=dict(t=50, b=30),
        title_text=f"Crypto Market Dashboard",
        xaxis_rangeslider_visible=False
    )
    return fig

# --- Dash App ---
app = Dash(__name__, external_stylesheets=[dbc.themes.CYBORG])

app.layout = dbc.Container([
    html.H3("Crypto Terminal — Live Charts", style={"textAlign": "center", "marginTop": 20}),
    dbc.Row([
        dbc.Col([
            html.Label("Select timeframe:"),
            dcc.Dropdown(
                id="timeframe",
                options=[{"label": tf, "value": tf} for tf in TIMEFRAMES],
                value="5m",
                clearable=False,
                style={"width": "150px"}
            )
        ], width="auto")
    ], justify="center"),
    dcc.Graph(id="live-chart"),
    dcc.Interval(id="interval-update", interval=3*1000, n_intervals=0)  # 3 секунды
], fluid=True)


@app.callback(
    Output("live-chart", "figure"),
    Input("interval-update", "n_intervals"),
    Input("timeframe", "value")
)
def update_chart(n, interval):
    data = asyncio.run(get_all_data(interval))
    fig = build_figure(data)
    return fig


if __name__ == "__main__":
    app.run(debug=True)
