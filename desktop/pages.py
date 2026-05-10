"""GUI Pages for Music Recommender App"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import asyncio
import threading
import json

# Global app reference
_app_instance = None

def set_app_instance(app):
    global _app_instance
    _app_instance = app


def run_async(coro):
    """Run async in new event loop"""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

def bg(task, on_success=None, on_error=None):
    """Run async task in background thread"""
    def _do():
        try:
            result = run_async(task)
            if on_success and _app_instance:
                _app_instance.after(0, lambda r=result: on_success(r))
        except Exception as e:
            if on_error and _app_instance:
                _app_instance.after(0, lambda: on_error(str(e)))
    
    threading.Thread(target=_do, daemon=True).start()


def render_track_card(parent, track, row, actions=None):
    """Рендер карточки трека"""
    from desktop.app import app
    card = ctk.CTkFrame(parent)
    card.grid(row=row, column=0, sticky="ew", padx=10, pady=4)
    card.grid_columnconfigure(1, weight=1)
    
    ctk.CTkLabel(card, text=str(row+1), width=30, font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, padx=10, pady=8)
    
    info = ctk.CTkFrame(card, fg_color="transparent")
    info.grid(row=0, column=1, sticky="w", pady=8)
    ctk.CTkLabel(info, text=track.get('title', 'Unknown'), font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w")
    
    meta = []
    if track.get('artist_name'): meta.append(track['artist_name'])
    if track.get('genre'): meta.append(track['genre'])
    if track.get('duration_seconds'):
        m, s = divmod(int(track['duration_seconds']), 60)
        meta.append(f"{m}:{s:02d}")
    
    ctk.CTkLabel(info, text=" | ".join(meta), font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")
    
    # Audio metrics if available
    if track.get('audio_features'):
        af = track['audio_features']
        metrics = []
        if af.get('danceability'): metrics.append(f"🎵 {af['danceability']:.2f}")
        if af.get('energy'): metrics.append(f"⚡ {af['energy']:.2f}")
        if metrics:
            ctk.CTkLabel(card, text="  ".join(metrics), font=ctk.CTkFont(size=10), text_color="#3498db").grid(row=1, column=1, sticky="w", padx=10, pady=(0, 6))
    
    # Actions
    col = 2
    if actions:
        for action in actions:
            btn = ctk.CTkButton(card, text=action['text'], width=action.get('width', 40), 
                               fg_color=action.get('color', "#3498db"), 
                               hover_color=action.get('hover_color', "#2980b9"),
                               command=action['command'])
            btn.grid(row=0, column=col, padx=3, pady=8)
            col += 1
    
    return card


# ==================== AUTH PAGE ====================

def show_auth_page(app):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=50, pady=50)
    frame.grid_columnconfigure(0, weight=1)
    
    ctk.CTkLabel(frame, text="🎵 Music Recommender", font=ctk.CTkFont(size=28, weight="bold")).grid(row=0, column=0, pady=(20, 10))
    ctk.CTkLabel(frame, text="Вход или регистрация", font=ctk.CTkFont(size=14)).grid(row=1, column=0, pady=(0, 30))
    
    # Existing users
    ctk.CTkLabel(frame, text="Существующие пользователи:", font=ctk.CTkFont(size=13, weight="bold")).grid(row=2, column=0, sticky="w", padx=20, pady=(10, 5))
    
    users_frame = ctk.CTkFrame(frame, fg_color="#2b2b2b")
    users_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
    users_frame.grid_columnconfigure(0, weight=1)
    
    def _on_users(users):
        print(f"DEBUG: Loaded {len(users)} users")
        # Clear existing buttons
        for w in users_frame.winfo_children():
            w.destroy()
        
        if not users:
            ctk.CTkLabel(users_frame, text="Нет пользователей", text_color="gray").grid(row=0, column=0, padx=10, pady=10)
            return
        
        for i, u in enumerate(users):
            btn = ctk.CTkButton(
                users_frame, 
                text=f" {u['username']}  |  {u['subscription_type']}", 
                command=lambda uid=u['user_id'], un=u['username']: app._set_auth(uid, un),
                width=350, 
                anchor="w",
                fg_color="#34495e",
                hover_color="#2c3e50"
            )
            btn.grid(row=i, column=0, padx=10, pady=5, sticky="w")
    
    from src.services import AuthService
    bg(AuthService.get_all_users(50), on_success=_on_users)
    
    # Register form
    ctk.CTkLabel(frame, text="— или создайте нового —", font=ctk.CTkFont(size=12), text_color="gray").grid(row=4, column=0, pady=20)
    
    ctk.CTkLabel(frame, text="Username").grid(row=5, column=0, sticky="w", padx=40)
    reg_username = ctk.CTkEntry(frame, width=250, placeholder_text="username")
    reg_username.grid(row=6, column=0, padx=40, pady=(0, 10))
    
    ctk.CTkLabel(frame, text="Email").grid(row=7, column=0, sticky="w", padx=40)
    reg_email = ctk.CTkEntry(frame, width=250, placeholder_text="email@example.com")
    reg_email.grid(row=8, column=0, padx=40, pady=(0, 10))
    
    ctk.CTkLabel(frame, text="Password").grid(row=9, column=0, sticky="w", padx=40)
    reg_password = ctk.CTkEntry(frame, width=250, placeholder_text="password", show="*")
    reg_password.grid(row=10, column=0, padx=40, pady=(0, 10))
    
    ctk.CTkLabel(frame, text="Age (optional)").grid(row=11, column=0, sticky="w", padx=40)
    reg_age = ctk.CTkEntry(frame, width=100, placeholder_text="25")
    reg_age.grid(row=12, column=0, padx=40, pady=(0, 10))
    
    ctk.CTkLabel(frame, text="Country (optional)").grid(row=13, column=0, sticky="w", padx=40)
    reg_country = ctk.CTkEntry(frame, width=150, placeholder_text="RU")
    reg_country.grid(row=14, column=0, padx=40, pady=(0, 10))
    
    reg_status = ctk.CTkLabel(frame, text="", text_color="red")
    reg_status.grid(row=15, column=0, pady=10)
    
    def _do_register():
        username = reg_username.get().strip()
        email = reg_email.get().strip()
        password = reg_password.get().strip()
        age = reg_age.get().strip()
        country = reg_country.get().strip()
        
        if not username or not password or not email:
            reg_status.configure(text="Заполните обязательные поля")
            return
        
        def _on_ok(user):
            app._set_auth(user['user_id'], user['username'])
        def _on_err(err):
            reg_status.configure(text=f"Ошибка: {err}")
        
        age_val = int(age) if age.isdigit() else None
        bg(AuthService.register(username, email, password, age_val, country), on_success=_on_ok, on_error=_on_err)
    
    ctk.CTkButton(frame, text="Зарегистрироваться и войти", command=_do_register, width=200, fg_color="#27ae60").grid(row=16, column=0, pady=15)


# ==================== CATALOG PAGE ====================

def show_catalog_page(app):
    frame = ctk.CTkScrollableFrame(app.main_frame)
    frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    frame.grid_columnconfigure(0, weight=1)
    
    # Header
    header = ctk.CTkFrame(frame, fg_color="transparent")
    header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
    ctk.CTkLabel(header, text="📚 Каталог треков", font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
    
    search_frame = ctk.CTkFrame(header, fg_color="transparent")
    search_frame.pack(side="right")
    search_entry = ctk.CTkEntry(search_frame, width=200, placeholder_text="Поиск...")
    search_entry.pack(side="left", padx=(0, 5))
    
    def _do_search():
        q = search_entry.get().strip()
        if not q:
            _load_tracks()
            return
        from src.services import TrackService
        def _on_ok(tracks): _render_tracks(tracks)
        bg(TrackService.search(q, 50), on_success=_on_ok)
    
    ctk.CTkButton(search_frame, text="🔍", width=40, command=_do_search).pack(side="left")
    
    # Import button
    ctk.CTkButton(header, text="📥 Импорт", command=lambda: _import_track_dialog(app), width=100, fg_color="#8e44ad").pack(side="right", padx=10)
    
    tracks_frame = ctk.CTkFrame(frame)
    tracks_frame.grid(row=1, column=0, sticky="ew")
    tracks_frame.grid_columnconfigure(0, weight=1)
    
    def _render_tracks(tracks):
        for w in tracks_frame.winfo_children(): w.destroy()
        if not tracks:
            ctk.CTkLabel(tracks_frame, text="Треки не найдены", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
            return
        
        for i, track in enumerate(tracks):
            actions = [
                {'text': '▶', 'width': 40, 'color': '#27ae60', 'command': lambda t=track: _play_track(app, t)},
                {'text': '♥', 'width': 40, 'color': '#e74c3c', 'command': lambda t=track: _like_track(app, t)},
                {'text': '➕', 'width': 40, 'color': '#3498db', 'command': lambda t=track: _add_to_playlist_dialog(app, t)},
            ]
            render_track_card(tracks_frame, track, i, actions)
    
    def _load_tracks():
        from src.services import TrackService
        def _on_ok(tracks): _render_tracks(tracks)
        bg(TrackService.get_all(100), on_success=_on_ok)
    
    _load_tracks()


def _play_track(app, track):
    """Воспроизведение трека"""
    from src.services import MLService
    async def _log():
        await MLService().log_event(app.user_id, track['track_id'], 'play_start', app.session_id)
        messagebox.showinfo("Play", f"▶ {track.get('title', 'Unknown')}")
    bg(_log())


def _like_track(app, track):
    """Лайк трека"""
    from src.services import MLService
    async def _log():
        await MLService().log_event(app.user_id, track['track_id'], 'like', app.session_id)
        messagebox.showinfo("Like", f"♥ {track.get('title', 'Unknown')}")
    bg(_log())


def _add_to_playlist_dialog(app, track):
    """Диалог добавления в плейлист"""
    dlg = ctk.CTkToplevel(app)
    dlg.title("Добавить в плейлист")
    dlg.geometry("300x250")
    dlg.grab_set()
    
    ctk.CTkLabel(dlg, text="Выберите плейлист:").pack(pady=(20, 10))
    
    from src.services import PlaylistService
    
    def _on_playlists(playlists):
        if not playlists:
            ctk.CTkLabel(dlg, text="Нет плейлистов", text_color="gray").pack(pady=10)
            ctk.CTkButton(dlg, text="Создать плейлист", command=lambda: _create_playlist_then_add(app, track, dlg), width=150).pack(pady=10)
            return
        
        for pl in playlists:
            btn = ctk.CTkButton(dlg, text=pl['name'], width=250,
                               command=lambda pid=pl['playlist_id']: _add_track_to_pl(app, pid, track['track_id'], dlg))
            btn.pack(pady=5)
    
    def _on_err(err):
        ctk.CTkLabel(dlg, text=f"Ошибка: {err}", text_color="red").pack(pady=10)
    
    bg(PlaylistService.get_user_playlists(app.user_id), on_success=_on_playlists, on_error=_on_err)


def _create_playlist_then_add(app, track, dlg):
    """Создать плейлист и добавить трек"""
    from src.services import PlaylistService
    name = f"My Playlist {len(dlg.winfo_children())}"
    async def _create():
        pid = await PlaylistService.create(app.user_id, name)
        if pid:
            await PlaylistService.add_track(pid, track['track_id'])
            dlg.destroy()
            messagebox.showinfo("OK", f"Плейлист создан и трек добавлен!")
    bg(_create())


def _add_track_to_pl(app, playlist_id, track_id, dlg):
    """Добавить трек в плейлист"""
    from src.services import PlaylistService
    async def _add():
        await PlaylistService.add_track(playlist_id, track_id)
        dlg.destroy()
        messagebox.showinfo("OK", "Трек добавлен в плейлист!")
    bg(_add())


def _import_track_dialog(app):
    """Диалог импорта трека"""
    file_path = filedialog.askopenfilename(
        title="Выберите аудиофайл",
        filetypes=[("Audio files", "*.mp3 *.wav *.ogg *.flac *.m4a")]
    )
    
    if not file_path:
        return
    
    from src.services import TrackService, MLService
    
    def _on_ok(result):
        if result:
            # Сохраняем признаки в ML store
            async def _save():
                await MLService().log_event(app.user_id, result['track_id'], 'play_start')
            bg(_save())
            messagebox.showinfo("Импорт", f"Трек импортирован: {result['title']}")
            show_catalog_page(app)
        else:
            messagebox.showerror("Ошибка", "Не удалось импортировать трек")
    
    def _on_err(err):
        messagebox.showerror("Ошибка импорта", str(err))
    
    bg(TrackService.import_track_with_features(file_path), on_success=_on_ok, on_error=_on_err)
