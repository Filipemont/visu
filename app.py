import dash
from dash import dcc, html, Input, Output, State, callback_context
import dash_bootstrap_components as dbc
import plotly.express as px
import pandas as pd
import ast
import io


def load_and_process_data():
    df = pd.read_csv('track_data_final.csv')
    
    df = df.dropna(subset=['artist_name', 'track_name'])
    
    df['album_release_date'] = pd.to_datetime(df['album_release_date'], errors='coerce')
    df['year'] = df['album_release_date'].dt.year
    df = df.dropna(subset=['year'])
    df['year'] = df['year'].astype(int)
    
    def parse_genres(x):
        try:
            val = ast.literal_eval(x)
            if isinstance(val, list):
                return val
            return []
        except:
            return []

    df['artist_genres_list'] = df['artist_genres'].apply(parse_genres)
    return df

df_main = load_and_process_data()

all_genres = [genre for sublist in df_main['artist_genres_list'] for genre in sublist]
top_genres = pd.Series(all_genres).value_counts().head(100).index.tolist()
top_genres.sort()

genre_options = [{'label': g.title(), 'value': g} for g in top_genres]
artist_options = [{'label': a, 'value': a} for a in sorted(df_main['artist_name'].unique())]


app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG],
                meta_tags=[{'name': 'viewport', 'content': 'width=device-width, initial-scale=1.0'}])
server = app.server

SIDEBAR_STYLE = {
    "padding": "2rem 1rem",
    "background-color": "#111",
    "overflow-y": "auto",
}

CONTENT_STYLE = {
    "padding": "2rem",
}

CARD_STYLE = {
    "box-shadow": "0 4px 8px 0 rgba(0, 0, 0, 0.2)",
    "margin-bottom": "20px",
    "border": "none"
}


sidebar = html.Div(
    [
        html.H2("Spotify Analytics", className="display-6", style={'color': '#1DB954', 'fontWeight': 'bold'}),
        html.Hr(),
        html.P("Filtre os dados para explorar as tendências.", className="lead", style={'fontSize': '14px'}),
        
        html.Label("📅 Intervalo de Anos", className="mt-3"),
        dcc.RangeSlider(
            id='year-slider',
            min=df_main['year'].min(),
            max=df_main['year'].max(),
            value=[df_main['year'].min(), df_main['year'].max()],
            marks={str(year): str(year) for year in range(df_main['year'].min(), df_main['year'].max()+1, 5)},
            step=1,
            tooltip={"placement": "bottom", "always_visible": True}
        ),
        
        html.Label("🎸 Gêneros (Top 100)", className="mt-3"),
        dcc.Dropdown(
            id='genre-dropdown',
            options=genre_options,
            multi=True,
            placeholder="Selecione gêneros...",
            className="text-dark"
        ),
        
        html.Label("🎤 Artista", className="mt-3"),
        dcc.Dropdown(
            id='artist-dropdown',
            options=artist_options,
            multi=True,
            placeholder="Busque um artista...",
            className="text-dark"
        ),
        
        html.Label("🔞 Conteúdo", className="mt-3"),
        dbc.Checklist(
            options=[{"label": "Incluir Conteúdo Explícito", "value": True}],
            value=[True],
            id="explicit-switch",
            switch=True,
        ),
        
        html.Hr(),
        dbc.Button("📥 Baixar Dados Filtrados", id="btn_csv", color="success", className="w-100"),
        dcc.Download(id="download-dataframe-csv"),
    ],
    style=SIDEBAR_STYLE,
)

content = html.Div(
    [
        dbc.Row([
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H5("Total de Faixas", className="card-title text-muted"),
                    html.H2(id='kpi-total-tracks', className="text-success")
                ])
            ], style=CARD_STYLE), width=12, md=4),
            
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H5("Média Popularidade", className="card-title text-muted"),
                    html.H2(id='kpi-avg-pop', className="text-info")
                ])
            ], style=CARD_STYLE), width=12, md=4),
            
            dbc.Col(dbc.Card([
                dbc.CardBody([
                    html.H5("Gênero Dominante", className="card-title text-muted"),
                    html.H2(id='kpi-top-genre', className="text-warning", style={'fontSize': '1.5rem'})
                ])
            ], style=CARD_STYLE), width=12, md=4),
        ]),

        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        html.Div([
                            html.Span("🏆 Top Artistas"),
                            dbc.RadioItems(
                                id='artist-metric-radio',
                                options=[
                                    {'label': 'Popularidade', 'value': 'artist_popularity'},
                                    {'label': 'Seguidores', 'value': 'artist_followers'}
                                ],
                                value='artist_popularity',
                                inline=True,
                                className="ms-auto",
                                style={'fontSize': '12px'}
                            )
                        ], className="d-flex justify-content-between align-items-center")
                    ]),
                    dbc.CardBody(dcc.Graph(id='graph-top-artists', config={'displayModeBar': False}))
                ], style=CARD_STYLE)
            ], width=12, lg=7),
            
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("🎼 Distribuição por Gênero"),
                    dbc.CardBody(dcc.Graph(id='graph-genre-treemap', config={'displayModeBar': False}))
                ], style=CARD_STYLE)
            ], width=12, lg=5),
        ]),

        dbc.Row([
            dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📅 Evolução da Popularidade"),
                    dbc.CardBody(dcc.Graph(id='graph-timeline', config={'displayModeBar': False}))
                ], style=CARD_STYLE)
            ], width=12)
        ]),
    ],
    style=CONTENT_STYLE
)

app.layout = dbc.Container(
    dbc.Row(
        [
            dbc.Col(sidebar, width=12, lg=3, className="bg-dark"),
            dbc.Col(content, width=12, lg=9),
        ]
    ),
    fluid=True
)

@app.callback(
    [Output('kpi-total-tracks', 'children'),
     Output('kpi-avg-pop', 'children'),
     Output('kpi-top-genre', 'children'),
     Output('graph-top-artists', 'figure'),
     Output('graph-genre-treemap', 'figure'),
     Output('graph-timeline', 'figure'),
     Output("download-dataframe-csv", "data")],
    [Input('year-slider', 'value'),
     Input('genre-dropdown', 'value'),
     Input('artist-dropdown', 'value'),
     Input('explicit-switch', 'value'),
     Input('artist-metric-radio', 'value'),
     Input("btn_csv", "n_clicks")],
    prevent_initial_call=False
)
def update_dashboard(year_range, selected_genres, selected_artists, explicit_val, artist_metric, n_clicks):
    dff = df_main.copy()
    dff = dff[(dff['year'] >= year_range[0]) & (dff['year'] <= year_range[1])]
    
    if not explicit_val or True not in explicit_val:
        dff = dff[dff['explicit'] == False]
        
    if selected_artists:
        dff = dff[dff['artist_name'].isin(selected_artists)]
        
    if selected_genres:
        dff = dff[dff['artist_genres_list'].apply(lambda x: any(g in x for g in selected_genres))]

    if dff.empty:
        empty_fig = {"layout": {"xaxis": {"visible": False}, "yaxis": {"visible": False}, "annotations": [{"text": "Sem dados", "showarrow": False}]}}
        return "0", "0", "-", empty_fig, empty_fig, empty_fig, None

    total_tracks = len(dff)
    avg_pop = f"{dff['track_popularity'].mean():.1f}"
    
    exploded_genres = dff.explode('artist_genres_list')
    if not exploded_genres.empty and exploded_genres['artist_genres_list'].notna().any():
        valid_genres = exploded_genres[exploded_genres['artist_genres_list'].astype(str).str.len() > 0]
        top_genre_name = valid_genres['artist_genres_list'].mode()[0].title() if not valid_genres.empty else "N/A"
    else:
        top_genre_name = "N/A"

    template = "plotly_dark"
    
    df_artist = dff.groupby('artist_name').agg({
        'track_popularity': 'mean',
        'artist_popularity': 'mean',
        'artist_followers': 'max',
        'track_id': 'count'
    }).reset_index()
    df_artist = df_artist.sort_values(by=artist_metric, ascending=False).head(10)
    
    fig_artists = px.bar(
        df_artist, x=artist_metric, y='artist_name', orientation='h',
        color=artist_metric, title=f"Top 10 Artistas ({artist_metric})",
        text_auto='.2s', template=template, color_continuous_scale='Greens'
    )
    fig_artists.update_layout(yaxis={'categoryorder':'total ascending'}, margin=dict(l=0, r=0, t=40, b=0))

    if 'exploded_genres' in locals() and not exploded_genres.empty:
        df_genre_counts = exploded_genres['artist_genres_list'].value_counts().head(20).reset_index()
        df_genre_counts.columns = ['genre', 'count']
        fig_treemap = px.treemap(
            df_genre_counts, path=['genre'], values='count', color='count',
            color_continuous_scale='Teal', title="Gêneros Dominantes", template=template
        )
    else:
        fig_treemap = px.treemap(names=["Sem Dados"], parents=[""], template=template)

    df_timeline = dff.groupby('year')['track_popularity'].mean().reset_index()
    fig_timeline = px.line(
        df_timeline, x='year', y='track_popularity', markers=True,
        title="Popularidade Média x Ano", template=template, color_discrete_sequence=['#1DB954']
    )

    ctx = dash.callback_context
    download_data = None
    if ctx.triggered and "btn_csv" in ctx.triggered[0]["prop_id"]:
        download_data = dcc.send_data_frame(dff.to_csv, "dados_spotify.csv")

    return (f"{total_tracks:,}", avg_pop, top_genre_name, 
            fig_artists, fig_treemap, fig_timeline, download_data)

if __name__ == '__main__':
    app.run(debug=False)