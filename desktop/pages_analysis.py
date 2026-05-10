"""Analysis Page - ML Diagnostics"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import asyncio
import threading
import json

from desktop.pages import bg, run_async


# ==================== ANALYSIS PAGE ====================

def show_analysis_page(app):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    frame.grid_columnconfigure(0, weight=1)
    
    # Header
    ctk.CTkLabel(frame, text="🔬 Анализ ML", font=ctk.CTkFont(size=22, weight="bold")).grid(row=0, column=0, pady=(0, 20))
    
    # Tabs
    tab_frame = ctk.CTkFrame(frame)
    tab_frame.grid(row=1, column=0, sticky="ew", pady=(0, 15))
    
    tabs = [
        ("tracks", "Треки"),
        ("clustering", "Кластеры"),
        ("profile", "Профиль"),
        ("breakdown", "Recommendations"),
    ]
    
    for i, (key, text) in enumerate(tabs):
        btn = ctk.CTkButton(tab_frame, text=text, width=120,
                           command=lambda k=key: _switch_analysis_tab(app, k, content_frame))
        btn.grid(row=0, column=i, padx=5, pady=5)
    
    content_frame = ctk.CTkFrame(frame)
    content_frame.grid(row=2, column=0, sticky="nsew", pady=10)
    content_frame.grid_columnconfigure(0, weight=1)
    content_frame.grid_rowconfigure(0, weight=1)
    
    _show_tracks_tab(app, content_frame)


def _switch_analysis_tab(app, tab, parent):
    for w in parent.winfo_children(): w.destroy()
    
    if tab == "tracks":
        _show_tracks_tab(app, parent)
    elif tab == "clustering":
        _show_clustering_tab(app, parent)
    elif tab == "profile":
        _show_profile_tab(app, parent)
    elif tab == "breakdown":
        _show_breakdown_tab(app, parent)


def _show_tracks_tab(app, parent):
    """Таблица треков с признаками"""
    from src.services import MLService
    
    info_label = ctk.CTkLabel(parent, text="Загрузка...", font=ctk.CTkFont(size=14))
    info_label.grid(row=0, column=0, pady=20)
    
    def _on_ok(tracks):
        for w in parent.winfo_children(): w.destroy()
        
        if not tracks:
            ctk.CTkLabel(parent, text="Нет треков", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
            return
        
        # Table header
        header = ctk.CTkFrame(parent, fg_color="#34495e")
        header.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 5))
        header.grid_columnconfigure(0, weight=1)
        
        cols = ["ID", "Название", "Артист", "Жанр", "Кластер", "Danceability", "Energy", "Valence"]
        for i, col in enumerate(cols):
            ctk.CTkLabel(header, text=col, font=ctk.CTkFont(size=11, weight="bold"), width=100 if i < 3 else 80).grid(row=0, column=i, padx=5, pady=8)
        
        # Rows
        for i, track in enumerate(tracks[:50]):  # Limit 50
            row = ctk.CTkFrame(parent)
            row.grid(row=i+1, column=0, sticky="ew", padx=10, pady=2)
            row.grid_columnconfigure(0, weight=1)
            
            af = track.get('audio_features', {}) or {}
            values = [
                str(track.get('track_id', '')),
                track.get('title', '')[:25],
                track.get('artist_name', '')[:15],
                track.get('genre', '')[:10],
                str(track.get('cluster_id', '-')),
                f"{af.get('danceability', 0):.2f}",
                f"{af.get('energy', 0):.2f}",
                f"{af.get('valence', 0):.2f}",
            ]
            
            for j, val in enumerate(values):
                ctk.CTkLabel(row, text=val, font=ctk.CTkFont(size=10), width=100 if j < 3 else 80).grid(row=0, column=j, padx=5, pady=4)
    
    bg(MLService().get_all_tracks_for_analysis(), on_success=_on_ok)


def _show_clustering_tab(app, parent):
    """Кластеризация и визуализация"""
    from src.services import MLService
    
    controls = ctk.CTkFrame(parent)
    controls.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
    controls.grid_columnconfigure(0, weight=1)
    
    ctk.CTkLabel(controls, text="Количество кластеров:").grid(row=0, column=0, padx=10, pady=10)
    
    k_var = tk.StringVar(value="5")
    k_combo = ctk.CTkComboBox(controls, values=["3", "4", "5", "6", "7", "8", "9", "10"], variable=k_var, width=80)
    k_combo.grid(row=0, column=1, padx=10, pady=10)
    
    method_var = tk.StringVar(value="pca")
    ctk.CTkRadioButton(controls, text="PCA", variable=method_var, value="pca").grid(row=0, column=2, padx=10)
    ctk.CTkRadioButton(controls, text="t-SNE", variable=method_var, value="tsne").grid(row=0, column=3, padx=10)
    
    result_text = ctk.CTkTextbox(parent, width=800, height=400, font=("Consolas", 10))
    result_text.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)
    
    def _run_clustering():
        result_text.delete("1.0", tk.END)
        result_text.insert("1.0", "Выполнение кластеризации...\n")
        
        n_clusters = int(k_var.get())
        method = method_var.get()
        
        async def _do():
            ml = MLService()
            clusters = await ml.run_clustering(n_clusters)
            stats = await ml.get_cluster_statistics()
            viz_data = await ml.get_visualization_data(method, n_clusters)
            return clusters, stats, viz_data
        
        def _on_ok(result):
            clusters, stats, viz_data = result
            
            output = f"=== Кластеризация ({method}, k={n_clusters}) ===\n\n"
            output += f"Всего треков: {len(clusters)}\n\n"
            
            output += "=== Статистика по кластерам ===\n"
            for cluster_id, stat in sorted(stats.items()):
                output += f"\nКластер {cluster_id}:\n"
                output += f"  Размер: {stat['size']} треков\n"
                output += f"  Основной жанр: {stat['top_genre']}\n"
                output += f"  Жанры: {stat['genres']}\n"
            
            output += f"\n=== Визуализация ({method}) ===\n"
            output += f"Точек: {len(viz_data['points'])}\n"
            if viz_data['points'][:5]:
                output += "Пример точек:\n"
                for p in viz_data['points'][:5]:
                    output += f"  ({p['x']:.3f}, {p['y']:.3f}) - {p['title']} [кластер {p['cluster']}]\n"
            
            result_text.delete("1.0", tk.END)
            result_text.insert("1.0", output)
        
        def _on_err(err):
            result_text.delete("1.0", tk.END)
            result_text.insert("1.0", f"Ошибка: {err}")
        
        bg(_do(), on_success=_on_ok, on_error=_on_err)
    
    ctk.CTkButton(controls, text="Запустить кластеризацию", command=_run_clustering, fg_color="#8e44ad").grid(row=0, column=4, padx=20)


def _show_profile_tab(app, parent):
    """Профиль пользователя"""
    from src.services import MLService
    
    info_label = ctk.CTkLabel(parent, text="Загрузка профиля...", font=ctk.CTkFont(size=14))
    info_label.grid(row=0, column=0, pady=20)
    
    def _on_ok(profile):
        for w in parent.winfo_children(): w.destroy()
        
        text = ctk.CTkTextbox(parent, width=800, height=500, font=("Consolas", 10))
        text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        output = "=== Профиль пользователя ===\n\n"
        
        # Session profile
        session = profile.get('session_profile', {})
        output += "Session Profile:\n"
        output += f"  Событий: {session.get('event_count', 0)}\n"
        output += f"  Веса событий: {session.get('event_weights', {})}\n"
        output += f"  Вектор ({len(session.get('vector', []))} компонент): {session.get('vector', [])[:5]}...\n\n"
        
        # Long-term profile
        long_term = profile.get('long_term_profile', {})
        output += "Long-Term Profile:\n"
        output += f"  Позитивных событий: {long_term.get('positive_count', 0)}\n"
        output += f"  Негативных событий: {long_term.get('negative_count', 0)}\n"
        output += f"  Вектор ({len(long_term.get('vector', []))} компонент): {long_term.get('vector', [])[:5]}...\n\n"
        
        # Combined
        combined = profile.get('combined_profile', {})
        output += "Combined Profile (0.7×Session + 0.3×LongTerm):\n"
        output += f"  Session weight: {combined.get('session_weight', 0.7)}\n"
        output += f"  Long-term weight: {combined.get('long_term_weight', 0.3)}\n"
        output += f"  Вектор: {combined.get('vector', [])[:5]}...\n"
        
        text.insert("1.0", output)
    
    bg(MLService().get_profile_breakdown(app.user_id), on_success=_on_ok)


def _show_breakdown_tab(app, parent):
    """Breakdown рекомендаций"""
    from src.services import MLService
    
    info_label = ctk.CTkLabel(parent, text="Загрузка...", font=ctk.CTkFont(size=14))
    info_label.grid(row=0, column=0, pady=20)
    
    def _on_ok(breakdown):
        for w in parent.winfo_children(): w.destroy()
        
        text = ctk.CTkTextbox(parent, width=800, height=500, font=("Consolas", 10))
        text.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        output = "=== Recommendation Breakdown ===\n\n"
        
        # Profile info
        profile = breakdown.get('profile', {})
        output += "Profile:\n"
        session = profile.get('session_profile', {})
        long_term = profile.get('long_term_profile', {})
        output += f"  Session events: {session.get('event_count', 0)}\n"
        output += f"  Long-term positive: {long_term.get('positive_count', 0)}\n"
        output += f"  Long-term negative: {long_term.get('negative_count', 0)}\n\n"
        
        # Candidate set
        output += f"Candidate set size: {breakdown.get('candidate_set_size', 0)}\n"
        output += f"Excluded tracks: {breakdown.get('excluded_tracks_count', 0)}\n\n"
        
        # Top candidates
        output += "Top Candidates:\n"
        for i, c in enumerate(breakdown.get('top_candidates', [])[:10]):
            output += f"  {i+1}. Track {c['track_id']}: score={c['score']:.4f}\n"
        
        text.insert("1.0", output)
    
    bg(MLService().get_recommendation_breakdown(app.user_id), on_success=_on_ok)
