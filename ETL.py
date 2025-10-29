
# /c:/Users/danie/OneDrive/Documentos/ETL PROJECT/ETL.py
# ETL simple para procesar pbp-2024.csv y generar top 10 mejores equipos (por victorias)
# Requisitos: pandas
# Uso: python ETL.py [ruta_al_csv]
# Si no se entrega ruta, se busca "pbp-2024.csv" en el mismo directorio.

import sys
import traceback
from pathlib import Path
from typing import Optional

import pandas as pd


# Archivo por defecto (en el directorio del script / workspace)
DEFAULT_FILE = Path.cwd() / "pbp-2024.csv"

def extract(path: Path) -> pd.DataFrame:
    # Lee el CSV tolerando comillas y columnas vacías generadas por comas extra
    df = pd.read_csv(
        path,
        # usar el motor C (más rápido) y permitir low_memory; si hay problemas usar engine='python' pero sin low_memory
        engine="c",
        quotechar='"',
        skipinitialspace=True,
        encoding="utf-8",
        low_memory=False
    )
    return df

def transform(df: pd.DataFrame) -> pd.DataFrame:
    # 1. Eliminar columnas sin nombre primero
    df = df.loc[:, [c for c in df.columns if c and not str(c).startswith("Unnamed")]]
    
    # 2. Normalizar nombres de columnas (strip espacios)
    df.columns = [str(c).strip() for c in df.columns]
    
    # 3. Verificar columnas requeridas
    required = {"GameId", "OffenseTeam", "TeamWin"}
    missing = required - set(df.columns)
    if missing:
        print(f"WARNING: Faltan columnas requeridas: {missing}")
        print("Columnas disponibles:", sorted(df.columns.tolist()))
        
    # 4. Asegurar tipos de datos correctos
    if "GameId" in df.columns:
        df["GameId"] = df["GameId"].astype(str)
    if "OffenseTeam" in df.columns:
        df["OffenseTeam"] = df["OffenseTeam"].astype(str)
    if "TeamWin" in df.columns:
        # Convertir a numérico y llenar NaN con 0
        df["TeamWin"] = pd.to_numeric(df["TeamWin"], errors="coerce").fillna(0).astype(int)
        print(f"INFO: Valores únicos en TeamWin: {sorted(df['TeamWin'].unique().tolist())}")
    
    return df
    # Cortar espacios en cadenas
    str_cols = df.select_dtypes(include=["object"]).columns
    for c in str_cols:
        df[c] = df[c].astype(str).str.strip().replace({"nan": pd.NA})
    # Columnas numéricas clave
    for col in ["TeamWin", "Yards", "IsTouchdown"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    # Asegurar GameId y OffenseTeam presentes
    if "GameId" in df.columns:
        df["GameId"] = df["GameId"].astype(str)
    if "OffenseTeam" in df.columns:
        df["OffenseTeam"] = df["OffenseTeam"].astype(str)
    return df

def compute_team_wins(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula victorias por equipo usando touchdowns y yardas para determinar el ganador."""
    
    required_cols = {"GameId", "OffenseTeam", "IsTouchdown", "Yards"}
    if not required_cols.issubset(df.columns):
        print(f"ERROR: Faltan columnas para calcular victorias. Necesarias: {required_cols}")
        print(f"Columnas disponibles: {sorted(df.columns.tolist())}")
        return pd.DataFrame(columns=["Team", "Wins"])
        
    # Usar solo las columnas necesarias y eliminar filas con NA
    sub = df[list(required_cols)].copy()
    na_count = sub.isna().sum()
    if na_count.any():
        print("WARNING: Filas con NA eliminadas:", na_count.to_dict())
    sub = sub.dropna()
    
    # Asegurar tipos
    sub["GameId"] = sub["GameId"].astype(str)
    sub["OffenseTeam"] = sub["OffenseTeam"].astype(str)
    sub["IsTouchdown"] = pd.to_numeric(sub["IsTouchdown"], errors="coerce").fillna(0).astype(int)
    sub["Yards"] = pd.to_numeric(sub["Yards"], errors="coerce").fillna(0).astype(int)
    
    print(f"\nINFO: Procesando {len(sub)} filas válidas")
    print(f"Juegos únicos: {len(sub['GameId'].unique())}")
    print(f"Equipos únicos: {len(sub['OffenseTeam'].unique())}")
    
    # Calcular puntos por equipo en cada juego (6 puntos por touchdown)
    game_scores = sub.groupby(["GameId", "OffenseTeam"]).agg({
        "IsTouchdown": lambda x: sum(x) * 6,  # 6 puntos por TD
        "Yards": "sum"  # yardas totales para desempate
    }).reset_index()
    game_scores = game_scores.rename(columns={"IsTouchdown": "Points"})
    
    # Para cada juego, determinar el ganador (equipo con más puntos)
    winners = []
    for game_id in game_scores["GameId"].unique():
        game = game_scores[game_scores["GameId"] == game_id]
        if len(game) > 1:  # asegurar que hay al menos dos equipos
            # Ordenar por puntos y yardas (desempate)
            game = game.sort_values(["Points", "Yards"], ascending=[False, False])
            if game.iloc[0]["Points"] > game.iloc[1]["Points"]:
                winners.append(game.iloc[0][["OffenseTeam"]].squeeze())
    
    if not winners:
        print("\nWARNING: No se encontraron ganadores")
        return pd.DataFrame(columns=["Team", "Wins"])
    
    # Contar victorias por equipo
    wins_dict = {}
    for team in winners:
        wins_dict[team] = wins_dict.get(team, 0) + 1
    
    wins = pd.DataFrame(list(wins_dict.items()), columns=["Team", "Wins"])
    wins = wins.sort_values("Wins", ascending=False).reset_index(drop=True)
    
    print(f"\nResultados: {len(wins)} equipos con victorias")
    return wins

def compute_additional_metrics(df: pd.DataFrame) -> pd.DataFrame:
    # Suma de yardas por equipo (opcional para desempate/información)
    if "OffenseTeam" in df.columns and "Yards" in df.columns:
        yards = df.groupby("OffenseTeam", dropna=True)["Yards"].sum().reset_index()
        yards = yards.rename(columns={"OffenseTeam": "Team", "Yards": "TotalYards"})
        return yards
    return pd.DataFrame(columns=["Team", "TotalYards"])

def load_and_report(wins: pd.DataFrame, yards: pd.DataFrame, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    # Unir métricas
    if not wins.empty:
        report = wins.merge(yards, on="Team", how="left") if not yards.empty else wins.copy()
        # Asegurar columna TotalYards existente y sin NaN
        if "TotalYards" not in report.columns:
            report["TotalYards"] = 0
        else:
            report["TotalYards"] = pd.to_numeric(report["TotalYards"], errors="coerce").fillna(0).astype(int)
        # Guardar CSV transformado y top 10
        report.to_csv(out_dir / "team_summary.csv", index=False)
        top10 = report.sort_values(["Wins", "TotalYards"], ascending=[False, False]).head(10)
        top10.to_csv(out_dir / "top_10_teams.csv", index=False)
        print("Top 10 equipos (por victorias):")
        print(top10.to_string(index=False))
    else:
        print("No se pudieron calcular victorias: faltan columnas necesarias (GameId, OffenseTeam, TeamWin).")

def main():
    try:
        path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_FILE
        if not path.exists():
            print(f"Archivo no encontrado: {path}")
            return
        print(f"Procesando: {path}")
        df = extract(path)
        df = transform(df)
        wins = compute_team_wins(df)
        yards = compute_additional_metrics(df)
        out_dir = path.parent / "etl_output"
        load_and_report(wins, yards, out_dir)
    except Exception:
        print("Ocurrió un error durante la ejecución:")
        traceback.print_exc()

if __name__ == "__main__":
    main()