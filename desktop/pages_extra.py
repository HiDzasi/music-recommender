"""More GUI Pages - Recommendations, Playlists, Analysis"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import asyncio
import threading
import json

from desktop.pages import render_track_card, bg, run_async


# ==================== RECOMMENDATIONS PAGE ====================

def show_recommendations_page(app):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    frame.grid_columnconfigure(0, weight=1)
    
    # Header
    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
    ctk.CTkLabel(header, text="🎯 Рекомендации", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
    
    ctk.CTkButton(header, text="🔄 Обновить", command=lambda: _load_recommendations(app, recs_frame), width=120).pack(side="right")
    
    # Info
    info_label = ctk.CTkLabel(header, text="", font=ctk.CTkFont(size=11), text_color="gray")
    info_label.pack(side="right", padx=10)
    
    recs_frame = ctk.CTkFrame(frame)
    recs_frame.grid(row=1, column=0, sticky="ew")
    recs_frame.grid_columnconfigure(0, weight=1)
    
    _load_recommendations(app, recs_frame)


def _load_recommendations(app, parent):
    """Загрузить рекомендации"""
    from src.services import MLService
    
    for w in parent.winfo_children(): w.destroy()
    ctk.CTkLabel(parent, text="Загрузка рекомендаций...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
    
    def _on_ok(result):
        for w in parent.winfo_children(): w.destroy()
        
        if not result.tracks:
            ctk.CTkLabel(parent, text="Нет рекомендаций. Послушайте треки для персонализации!", font=ctk.CTkFont(size=13)).grid(row=0, column=0, pady=40)
            return
        
        for i, track in enumerate(result.tracks):
            # Add ML score info
            track['ml_score'] = track.get('final_score', 0)
            
            actions = [
                {'text': '▶', 'width': 40, 'color': '#27ae60', 'command': lambda t=track: _play_rec_track(app, t)},
                {'text': '♥', 'width': 40, 'color': '#e74c3c', 'command': lambda t=track: _like_rec_track(app, t)},
                {'text': '➕', 'width': 40, 'color': '#3498db', 'command': lambda t=track: _add_to_playlist_dialog(app, t)},
            ]
            render_track_card(parent, track, i, actions)
    
    def _on_err(err):
        for w in parent.winfo_children(): w.destroy()
        ctk.CTkLabel(parent, text=f"Ошибка: {err}", text_color="red").grid(row=0, column=0, pady=40)
    
    bg(MLService().get_recommendations(app.user_id, app.session_id), on_success=_on_ok, on_error=_on_err)


def _play_rec_track(app, track):
    from src.services import MLService
    async def _log():
        await MLService().log_event(app.user_id, track['track_id'], 'play_complete', app.session_id)
        messagebox.showinfo("Play", f"▶ {track.get('title', 'Unknown')}")
        # Refresh after play
        show_recommendations_page(app)
    bg(_log())


def _like_rec_track(app, track):
    from src.services import MLService
    async def _log():
        await MLService().log_event(app.user_id, track['track_id'], 'like', app.session_id)
        messagebox.showinfo("Like", f"♥ {track.get('title', 'Unknown')}")
    bg(_log())


# ==================== PLAYLISTS PAGE ====================

def show_playlists_page(app):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    frame.grid_columnconfigure(0, weight=1)
    
    # Header
    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
    ctk.CTkLabel(header, text="📋 Плейлисты", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
    ctk.CTkButton(header, text="+ Создать", command=lambda: _create_playlist_dialog(app), width=100, fg_color="#27ae60").pack(side="right")
    
    playlists_frame = ctk.CTkFrame(frame)
    playlists_frame.grid(row=1, column=0, sticky="ew")
    playlists_frame.grid_columnconfigure(0, weight=1)
    
    from src.services import PlaylistService
    
    def _on_ok(playlists):
        for w in playlists_frame.winfo_children(): w.destroy()
        
        if not playlists:
            ctk.CTkLabel(playlists_frame, text="Нет плейлистов. Создайте первый!", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
            return
        
        for i, pl in enumerate(playlists):
            row = ctk.CTkFrame(playlists_frame)
            row.grid(row=i, column=0, sticky="ew", padx=10, pady=5)
            row.grid_columnconfigure(0, weight=1)
            
            ctk.CTkLabel(row, text=pl['name'], font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, padx=15, pady=10, sticky="w")
            if pl.get('description'):
                ctk.CTkLabel(row, text=pl['description'], font=ctk.CTkFont(size=11), text_color="gray").grid(row=1, column=0, padx=15, pady=(0, 10), sticky="w")
            
            btns = ctk.CTkFrame(row, fg_color="transparent")
            btns.grid(row=0, column=1, rowspan=2, padx=10, pady=10)
            ctk.CTkButton(btns, text="Открыть", width=80, command=lambda p=pl: _open_playlist(app, p)).pack(side="left", padx=3)
            ctk.CTkButton(btns, text="✕", width=40, fg_color="#c0392b", command=lambda p=pl: _delete_playlist(app, p)).pack(side="left", padx=3)
    
    bg(PlaylistService.get_user_playlists(app.user_id), on_success=_on_ok)


def _create_playlist_dialog(app):
    dlg = ctk.CTkToplevel(app)
    dlg.title("Новый плейлист")
    dlg.geometry("350x200")
    dlg.grab_set()
    
    ctk.CTkLabel(dlg, text="Название:").pack(pady=(20, 5))
    name_entry = ctk.CTkEntry(dlg, width=250)
    name_entry.pack(pady=5)
    
    ctk.CTkLabel(dlg, text="Описание (необязательно):").pack(pady=(5, 5))
    desc_entry = ctk.CTkEntry(dlg, width=250)
    desc_entry.pack(pady=5)
    
    from src.services import PlaylistService
    
    def _do_create():
        name = name_entry.get().strip()
        desc = desc_entry.get().strip() or None
        if not name:
            messagebox.showwarning("Внимание", "Введите название")
            return
        
        def _on_ok(pid):
            dlg.destroy()
            show_playlists_page(app)
        bg(PlaylistService.create(app.user_id, name, desc), on_success=_on_ok)
    
    ctk.CTkButton(dlg, text="Создать", command=_do_create, width=120).pack(pady=15)


def _delete_playlist(app, playlist):
    if not messagebox.askyesno("Удалить", f"Удалить плейлист '{playlist['name']}'?"):
        return
    from src.services import PlaylistService
    def _on_ok(_): show_playlists_page(app)
    bg(PlaylistService.delete(playlist['playlist_id']), on_success=_on_ok)


def _open_playlist(app, playlist):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    frame.grid_columnconfigure(0, weight=1)
    
    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
    ctk.CTkLabel(header, text=playlist['name'], font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
    ctk.CTkButton(header, text="← Назад", command=lambda: show_playlists_page(app), width=100).pack(side="right")
    ctk.CTkButton(header, text="+ Добавить", command=lambda: _add_track_to_pl_dialog(app, playlist), width=100, fg_color="#27ae60").pack(side="right", padx=10)
    
    pl_frame = ctk.CTkFrame(frame)
    pl_frame.grid(row=1, column=0, sticky="ew")
    pl_frame.grid_columnconfigure(0, weight=1)
    
    from src.services import PlaylistService
    
    def _on_ok(tracks):
        for w in pl_frame.winfo_children(): w.destroy()
        if not tracks:
            ctk.CTkLabel(pl_frame, text="Плейлист пуст", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
            return
        
        for i, track in enumerate(tracks):
            row = ctk.CTkFrame(pl_frame)
            row.grid(row=i, column=0, sticky="ew", padx=10, pady=4)
            row.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(row, text=str(i+1), width=30, font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, padx=10, pady=8)
            
            info = ctk.CTkFrame(row, fg_color="transparent")
            info.grid(row=0, column=1, sticky="w", pady=8)
            ctk.CTkLabel(info, text=track['title'], font=ctk.CTkFont(size=13, weight="bold")).pack(anchor="w")
            meta = []
            if track.get('artist_name'): meta.append(track['artist_name'])
            if track.get('genre'): meta.append(track['genre'])
            ctk.CTkLabel(info, text=" | ".join(meta), font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")
            
            ctk.CTkButton(row, text="✕", width=40, fg_color="#c0392b",
                         command=lambda pid=playlist['playlist_id'], tid=track['track_id']: _remove_from_pl(app, pid, tid, playlist)).grid(row=0, column=2, padx=10, pady=8)
    
    bg(PlaylistService.get_tracks(playlist['playlist_id']), on_success=_on_ok)


def _add_track_to_pl_dialog(app, playlist):
    dlg = ctk.CTkToplevel(app)
    dlg.title("Добавить трек")
    dlg.geometry("300x150")
    dlg.grab_set()
    
    ctk.CTkLabel(dlg, text="ID трека:").pack(pady=(20, 5))
    tid_entry = ctk.CTkEntry(dlg, width=200)
    tid_entry.pack(pady=5)
    
    from src.services import PlaylistService, TrackService
    
    def _do_add():
        tid = tid_entry.get().strip()
        if not tid:
            messagebox.showwarning("Внимание", "Введите ID трека")
            return
        
        async def _check_and_add():
            t = await TrackService.get_by_id(int(tid))
            if not t: return False
            return await PlaylistService.add_track(playlist['playlist_id'], int(tid))
        
        def _on_ok(ok):
            if ok:
                dlg.destroy()
                _open_playlist(app, playlist)
            else:
                messagebox.showerror("Ошибка", "Трек не найден")
        
        bg(_check_and_add(), on_success=_on_ok)
    
    ctk.CTkButton(dlg, text="Добавить", command=_do_add, width=120).pack(pady=15)


def _remove_from_pl(app, playlist_id, track_id, playlist):
    from src.services import PlaylistService
    def _on_ok(_): _open_playlist(app, playlist)
    bg(PlaylistService.remove_track(playlist_id, track_id), on_success=_on_ok)
