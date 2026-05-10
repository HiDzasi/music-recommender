"""
Music Recommender Desktop App — ML Prototype
"""
import customtkinter as ctk
import tkinter as tk
import asyncio
import threading
import sys
import os
import json
from datetime import datetime
from tkinter import messagebox

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.database import Database
from src.services import AuthService, TrackService, PlaylistService, MLService
from src.core.config import config

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Global app instance
app = None

def log(msg): 
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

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
            if on_success and app:
                app.after(0, lambda r=result: on_success(r))
        except Exception as e:
            log(f"ERROR: {e}")
            if on_error and app:
                app.after(0, lambda: on_error(str(e)))
    threading.Thread(target=_do, daemon=True).start()


class MusicRecommenderApp(ctk.CTk):
    def __init__(self):
        global app
        app = self
        super().__init__()
        
        # Set app instance for pages
        from desktop.pages import set_app_instance
        set_app_instance(app)
        
        self.title("Music Recommender ML System")
        self.geometry("1200x750")
        self.user_id = None
        self.username = None
        self.session_id = None
        self.ml_service = MLService()
        self.current_session = None
        
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._create_sidebar()
        
        self.main_frame = ctk.CTkFrame(self, corner_radius=0)
        self.main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(0, weight=1)
        
        self._check_db()

    def _create_sidebar(self):
        self.sidebar = ctk.CTkFrame(self, width=180, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        ctk.CTkLabel(self.sidebar, text="Music\nRecommender\nML", font=ctk.CTkFont(size=18, weight="bold")).grid(row=0, column=0, padx=15, pady=20)
        
        self.user_label = ctk.CTkLabel(self.sidebar, text="Не авторизован", font=ctk.CTkFont(size=11), text_color="gray")
        self.user_label.grid(row=1, column=0, padx=15, pady=(0, 20))
        
        self.nav_buttons = {}
        nav_items = [
            ("auth", "Авторизация"),
            ("catalog", "Каталог"),
            ("recommendations", "Рекомендации"),
            ("playlists", "Плейлисты"),
            ("analysis", "Анализ ML"),
        ]
        for i, (key, text) in enumerate(nav_items, start=2):
            btn = ctk.CTkButton(self.sidebar, text=text, command=lambda k=key: self._navigate(k), state="disabled" if key != "auth" else "normal")
            btn.grid(row=i, column=0, padx=10, pady=4, sticky="ew")
            self.nav_buttons[key] = btn
        
        self.logout_btn = ctk.CTkButton(self.sidebar, text="Выйти", command=self._logout, fg_color="#c0392b", state="disabled")
        self.logout_btn.grid(row=10, column=0, padx=10, pady=10, sticky="ew")
    
    def _navigate(self, page):
        if page == "auth" and self.user_id: return
        for f in self.main_frame.winfo_children(): f.destroy()
        getattr(self, f"_show_{page}_page", lambda: None)()

    def _set_auth(self, user_id, username):
        self.user_id = user_id
        self.username = username
        self.user_label.configure(text=f"👤 {username}", text_color="white")
        for key, btn in self.nav_buttons.items():
            btn.configure(state="normal" if key != "auth" else "disabled")
        self.logout_btn.configure(state="normal")
        self._navigate("recommendations")

    def _logout(self):
        self.user_id = self.username = self.session_id = None
        self.user_label.configure(text="Не авторизован", text_color="gray")
        for key, btn in self.nav_buttons.items():
            btn.configure(state="normal" if key == "auth" else "disabled")
        self.logout_btn.configure(state="disabled")
        self._show_auth_page()
    
    def _check_db(self):
        def _check():
            try:
                run_async(Database.fetch("SELECT 1"))
                self.after(0, self._show_auth_page)
            except Exception as e:
                self.after(0, lambda: self._show_db_error(str(e)))
        threading.Thread(target=_check, daemon=True).start()
    
    def _show_db_error(self, error):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=50, pady=50)
        ctk.CTkLabel(frame, text="Нет подключения к БД", font=ctk.CTkFont(size=20, weight="bold"), text_color="red").grid(row=0, column=0, pady=20)
        ctk.CTkLabel(frame, text=str(error), font=ctk.CTkFont(size=12)).grid(row=1, column=0, pady=10)
        ctk.CTkButton(frame, text="Обновить", command=self._check_db).grid(row=2, column=0, pady=20)

    def _show_auth_page(self):
        from desktop.pages import show_auth_page
        show_auth_page(self)
    
    def _show_catalog_page(self):
        from desktop.pages import show_catalog_page
        show_catalog_page(self)
    
    def _show_recommendations_page(self):
        from desktop.pages_extra import show_recommendations_page
        show_recommendations_page(self)
    
    def _show_playlists_page(self):
        from desktop.pages_extra import show_playlists_page
        show_playlists_page(self)
    
    def _show_analysis_page(self):
        from desktop.pages_analysis import show_analysis_page
        show_analysis_page(self)

    # ==================== LOGIN ====================

    def _show_login_screen(self):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=50, pady=50)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="Music Recommender", font=ctk.CTkFont(size=28, weight="bold")).grid(row=0, column=0, pady=(30, 10))
        ctk.CTkLabel(frame, text="Выберите пользователя или создайте нового", font=ctk.CTkFont(size=14)).grid(row=1, column=0, pady=(0, 20))

        # Список существующих пользователей
        self.user_select_frame = ctk.CTkFrame(frame)
        self.user_select_frame.grid(row=2, column=0, padx=40, pady=10, sticky="ew")
        self.user_select_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self.user_select_frame, text="Существующие пользователи:", font=ctk.CTkFont(size=13, weight="bold")).grid(row=0, column=0, sticky="w", padx=10, pady=(10, 5))

        self.user_listbox_frame = ctk.CTkFrame(self.user_select_frame)
        self.user_listbox_frame.grid(row=1, column=0, padx=10, pady=5, sticky="ew")
        self.user_listbox_frame.grid_columnconfigure(0, weight=1)

        self.user_buttons = {}
        self._load_user_list()

        # Разделитель
        ctk.CTkLabel(frame, text="— или создайте нового —", font=ctk.CTkFont(size=12), text_color="gray").grid(row=3, column=0, pady=15)

        # Форма регистрации
        ctk.CTkLabel(frame, text="Username").grid(row=4, column=0, sticky="w", padx=40)
        self.login_username = ctk.CTkEntry(frame, placeholder_text="username")
        self.login_username.grid(row=5, column=0, padx=40, pady=(0, 10), sticky="ew")
        ctk.CTkLabel(frame, text="Password").grid(row=6, column=0, sticky="w", padx=40)
        self.login_password = ctk.CTkEntry(frame, placeholder_text="password", show="*")
        self.login_password.grid(row=7, column=0, padx=40, pady=(0, 10), sticky="ew")
        ctk.CTkLabel(frame, text="Email").grid(row=8, column=0, sticky="w", padx=40)
        self.login_email = ctk.CTkEntry(frame, placeholder_text="email@example.com")
        self.login_email.grid(row=9, column=0, padx=40, pady=(0, 10), sticky="ew")
        ctk.CTkButton(frame, text="Создать и войти", command=self._do_register, width=200, fg_color="#27ae60", hover_color="#2ecc71").grid(row=10, column=0, pady=15)

        self.login_status = ctk.CTkLabel(frame, text="", text_color="red")
        self.login_status.grid(row=11, column=0, pady=10)

    def _load_user_list(self):
        """Загрузить список пользователей для выбора"""
        for w in self.user_listbox_frame.winfo_children():
            w.destroy()
        self.user_buttons = {}

        def _on_ok(users):
            if not users:
                ctk.CTkLabel(self.user_listbox_frame, text="Нет пользователей", font=ctk.CTkFont(size=12), text_color="gray").grid(row=0, column=0, padx=10, pady=10)
                return
            for i, u in enumerate(users):
                btn = ctk.CTkButton(
                    self.user_listbox_frame,
                    text=f"  {u.username}  ({u.subscription_type})",
                    command=lambda uid=u.user_id, un=u.username: self._quick_login(uid, un),
                    width=280, anchor="w",
                )
                btn.grid(row=i, column=0, padx=10, pady=3, sticky="w")
                self.user_buttons[u.user_id] = btn

        def _on_err(err):
            ctk.CTkLabel(self.user_listbox_frame, text="Ошибка загрузки", font=ctk.CTkFont(size=12), text_color="red").grid(row=0, column=0, padx=10, pady=10)

        bg(UserRepository.get_all(50), on_success=_on_ok, on_error=_on_err)

    def _quick_login(self, user_id, username):
        """Быстрый вход без пароля"""
        log(f"Быстрый вход: {username} (id={user_id})")
        self._set_auth(user_id, username)
        self._navigate("recommendations")

    def _do_register(self):
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()
        email = self.login_email.get().strip()
        if not username or not password or not email:
            self.login_status.configure(text="Заполните все поля")
            return
        log(f"Регистрация: {username}")
        self.login_status.configure(text="Регистрация...")
        def _on_ok(user):
            run_async(ProfileRepository.create(user.user_id, {"top_genres": []}, {"total_events": 0}))
            self._set_auth(user.user_id, user.username)
            self._navigate("recommendations")
        def _on_err(err):
            self.login_status.configure(text=f"Ошибка: {err}")
        bg(UserRepository.create(UserCreateDTO(username=username, email=email, password=password)), on_success=_on_ok, on_error=_on_err)

    # ==================== RECOMMENDATIONS ====================

    def _show_recommendations_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        ctk.CTkLabel(header, text="Рекомендации", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="Обновить", command=lambda: self._load_recommendations(frame), width=120).pack(side="right")
        self.rec_list_frame = ctk.CTkFrame(frame)
        self.rec_list_frame.grid(row=1, column=0, sticky="ew")
        self.rec_list_frame.grid_columnconfigure(0, weight=1)
        self._load_recommendations(frame)

    def _load_recommendations(self, parent_frame):
        if not hasattr(self, 'rec_list_frame') or not self.rec_list_frame.winfo_exists():
            return
        for w in self.rec_list_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.rec_list_frame, text="Загрузка...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
        def _on_ok(tracks):
            self._render_track_list(tracks, show_add=True, show_like=True)
        def _on_err(err):
            self._show_error(err)
        bg(RecommendationService.get_recommendations(self.user_id), on_success=_on_ok, on_error=_on_err)

    # ==================== TRACKS ====================

    def _show_tracks_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        ctk.CTkLabel(header, text="Каталог треков", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        sf = ctk.CTkFrame(header, fg_color="transparent")
        sf.pack(side="right")
        self.track_search = ctk.CTkEntry(sf, width=200, placeholder_text="Поиск...")
        self.track_search.pack(side="left", padx=(0, 5))
        ctk.CTkButton(sf, text="Найти", width=80, command=lambda: self._search_tracks(frame)).pack(side="left")
        self.tracks_list_frame = ctk.CTkFrame(frame)
        self.tracks_list_frame.grid(row=1, column=0, sticky="ew")
        self.tracks_list_frame.grid_columnconfigure(0, weight=1)
        self._load_tracks(frame)

    def _load_tracks(self, parent_frame):
        if not hasattr(self, 'tracks_list_frame') or not self.tracks_list_frame.winfo_exists():
            return
        for w in self.tracks_list_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.tracks_list_frame, text="Загрузка...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
        def _on_ok(tracks):
            self._render_track_list(tracks, show_add=True, show_like=True)
        def _on_err(err):
            self._show_error(err)
        bg(TrackRepository.get_all(100), on_success=_on_ok, on_error=_on_err)

    def _search_tracks(self, parent_frame):
        q = self.track_search.get().strip()
        if not q:
            self._load_tracks(parent_frame)
            return
        log(f"Поиск: '{q}'")
        def _on_ok(tracks):
            self._render_track_list(tracks, show_add=True, show_like=True)
        bg(TrackRepository.search(q, 50), on_success=_on_ok)

    # ==================== LIKED ====================

    def _show_liked_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="Понравившиеся треки", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, pady=(0, 15))
        self.liked_list_frame = ctk.CTkFrame(frame)
        self.liked_list_frame.grid(row=1, column=0, sticky="ew")
        self.liked_list_frame.grid_columnconfigure(0, weight=1)
        self._load_liked()

    def _load_liked(self):
        if not hasattr(self, 'liked_list_frame') or not self.liked_list_frame.winfo_exists():
            return
        for w in self.liked_list_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.liked_list_frame, text="Загрузка...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
        def _on_ok(track_ids):
            if not track_ids:
                ctk.CTkLabel(self.liked_list_frame, text="Пока нет лайкнутых треков", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
                return
            async def _get_tracks():
                tracks = []
                for tid in track_ids:
                    t = await TrackRepository.get_by_id(tid)
                    if t:
                        tracks.append(t)
                return tracks
            bg(_get_tracks(), on_success=lambda tracks: self._render_track_list(tracks, show_add=True, show_like=False, show_remove_like=True))
        bg(EventRepository.get_user_liked_track_ids(self.user_id), on_success=_on_ok)

    # ==================== ADDED ====================

    def _show_added_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="Добавленные треки", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, pady=(0, 15))
        self.added_list_frame = ctk.CTkFrame(frame)
        self.added_list_frame.grid(row=1, column=0, sticky="ew")
        self.added_list_frame.grid_columnconfigure(0, weight=1)
        self._load_added()

    def _load_added(self):
        if not hasattr(self, 'added_list_frame') or not self.added_list_frame.winfo_exists():
            return
        for w in self.added_list_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.added_list_frame, text="Загрузка...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
        def _on_ok(track_ids):
            if not track_ids:
                ctk.CTkLabel(self.added_list_frame, text="Пока нет добавленных треков", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
                return
            async def _get_tracks():
                tracks = []
                for tid in track_ids:
                    t = await TrackRepository.get_by_id(tid)
                    if t:
                        tracks.append(t)
                return tracks
            bg(_get_tracks(), on_success=lambda tracks: self._render_track_list(tracks, show_add=False, show_like=True, show_remove_added=True))
        bg(EventRepository.get_user_added_track_ids(self.user_id), on_success=_on_ok)

    # ==================== PLAYLISTS ====================

    def _show_playlists_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        ctk.CTkLabel(header, text="Плейлисты", font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="+ Создать", command=self._create_playlist_dialog, width=120, fg_color="#27ae60").pack(side="right")
        self.playlists_frame = ctk.CTkFrame(frame)
        self.playlists_frame.grid(row=1, column=0, sticky="ew")
        self.playlists_frame.grid_columnconfigure(0, weight=1)
        self._load_playlists()

    def _load_playlists(self):
        if not hasattr(self, 'playlists_frame') or not self.playlists_frame.winfo_exists():
            return
        for w in self.playlists_frame.winfo_children():
            w.destroy()
        ctk.CTkLabel(self.playlists_frame, text="Загрузка...", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
        def _on_ok(playlists):
            if not playlists:
                ctk.CTkLabel(self.playlists_frame, text="Нет плейлистов. Создайте первый!", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
                return
            for i, pl in enumerate(playlists):
                row = ctk.CTkFrame(self.playlists_frame)
                row.grid(row=i, column=0, sticky="ew", padx=10, pady=5)
                row.grid_columnconfigure(0, weight=1)
                ctk.CTkLabel(row, text=pl.name, font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, padx=15, pady=10, sticky="w")
                if pl.description:
                    ctk.CTkLabel(row, text=pl.description, font=ctk.CTkFont(size=11), text_color="gray").grid(row=1, column=0, padx=15, pady=(0, 10), sticky="w")
                btns = ctk.CTkFrame(row, fg_color="transparent")
                btns.grid(row=0, column=1, rowspan=2, padx=10, pady=10)
                ctk.CTkButton(btns, text="Открыть", width=80, command=lambda p=pl: self._open_playlist(p)).pack(side="left", padx=3)
                ctk.CTkButton(btns, text="✏", width=40, command=lambda p=pl: self._edit_playlist_dialog(p)).pack(side="left", padx=3)
                ctk.CTkButton(btns, text="✕", width=40, fg_color="#c0392b", hover_color="#e74c3c", command=lambda p=pl: self._delete_playlist(p)).pack(side="left", padx=3)
        bg(PlaylistRepository.get_user_playlists(self.user_id), on_success=_on_ok)

    def _create_playlist_dialog(self):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Новый плейлист")
        dlg.geometry("350x200")
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="Название:").pack(pady=(20, 5))
        name_entry = ctk.CTkEntry(dlg, width=250)
        name_entry.pack(pady=5)
        ctk.CTkLabel(dlg, text="Описание (необязательно):").pack(pady=(5, 5))
        desc_entry = ctk.CTkEntry(dlg, width=250)
        desc_entry.pack(pady=5)
        def _do_create():
            name = name_entry.get().strip()
            desc = desc_entry.get().strip() or None
            if not name:
                messagebox.showwarning("Внимание", "Введите название")
                return
            def _on_ok(_):
                dlg.destroy()
                self._load_playlists()
            bg(PlaylistRepository.create(PlaylistCreateDTO(user_id=self.user_id, name=name, description=desc)), on_success=_on_ok)
        ctk.CTkButton(dlg, text="Создать", command=_do_create, width=120).pack(pady=15)

    def _edit_playlist_dialog(self, playlist):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Редактировать плейлист")
        dlg.geometry("350x200")
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="Название:").pack(pady=(20, 5))
        name_entry = ctk.CTkEntry(dlg, width=250)
        name_entry.insert(0, playlist.name)
        name_entry.pack(pady=5)
        ctk.CTkLabel(dlg, text="Описание:").pack(pady=(5, 5))
        desc_entry = ctk.CTkEntry(dlg, width=250)
        if playlist.description:
            desc_entry.insert(0, playlist.description)
        desc_entry.pack(pady=5)
        def _do_save():
            name = name_entry.get().strip()
            desc = desc_entry.get().strip() or None
            if not name:
                messagebox.showwarning("Внимание", "Введите название")
                return
            def _on_ok(_):
                dlg.destroy()
                self._load_playlists()
            bg(PlaylistRepository.update(playlist.playlist_id, PlaylistUpdateDTO(name=name, description=desc)), on_success=_on_ok)
        ctk.CTkButton(dlg, text="Сохранить", command=_do_save, width=120).pack(pady=15)

    def _delete_playlist(self, playlist):
        if not messagebox.askyesno("Удалить", f"Удалить плейлист '{playlist.name}'?"):
            return
        def _on_ok(_):
            self._load_playlists()
        bg(PlaylistRepository.delete(playlist.playlist_id), on_success=_on_ok)

    def _open_playlist(self, playlist):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        frame.grid_columnconfigure(0, weight=1)
        header = ctk.CTkFrame(frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 15))
        ctk.CTkLabel(header, text=playlist.name, font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
        ctk.CTkButton(header, text="← Назад", command=self._show_playlists_page, width=100).pack(side="right")
        ctk.CTkButton(header, text="+ Добавить трек", command=lambda: self._add_track_to_playlist(playlist), width=140, fg_color="#27ae60").pack(side="right", padx=10)
        pl_frame = ctk.CTkFrame(frame)
        pl_frame.grid(row=1, column=0, sticky="ew")
        pl_frame.grid_columnconfigure(0, weight=1)
        def _on_ok(tracks):
            if not tracks:
                ctk.CTkLabel(pl_frame, text="Плейлист пуст. Добавьте треки!", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
                return
            for i, t in enumerate(tracks):
                row = ctk.CTkFrame(pl_frame)
                row.grid(row=i, column=0, sticky="ew", padx=10, pady=4)
                row.grid_columnconfigure(1, weight=1)
                ctk.CTkLabel(row, text=str(i+1), width=30, font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=(15, 10), pady=8)
                info = ctk.CTkFrame(row, fg_color="transparent")
                info.grid(row=0, column=1, sticky="w", pady=8)
                ctk.CTkLabel(info, text=t.title, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w")
                meta = []
                if t.artist_name: meta.append(t.artist_name)
                if t.genre: meta.append(t.genre)
                ctk.CTkLabel(info, text=" | ".join(meta), font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")
                ctk.CTkButton(row, text="✕", width=40, fg_color="#c0392b", hover_color="#e74c3c",
                              command=lambda pid=playlist.playlist_id, tid=t.track_id: self._remove_from_playlist(pid, tid)).grid(row=0, column=2, padx=10, pady=8)
        bg(PlaylistRepository.get_tracks(playlist.playlist_id), on_success=_on_ok)

    def _add_track_to_playlist(self, playlist):
        dlg = ctk.CTkToplevel(self)
        dlg.title("Добавить трек")
        dlg.geometry("400x400")
        dlg.grab_set()
        ctk.CTkLabel(dlg, text="ID трека:").pack(pady=(20, 5))
        tid_entry = ctk.CTkEntry(dlg, width=250)
        tid_entry.pack(pady=5)
        def _do_add():
            tid = tid_entry.get().strip()
            if not tid:
                messagebox.showwarning("Внимание", "Введите ID трека")
                return
            def _on_ok(ok):
                if ok:
                    dlg.destroy()
                    self._open_playlist(playlist)
                else:
                    messagebox.showerror("Ошибка", "Трек не найден")
            async def _check_and_add():
                t = await TrackRepository.get_by_id(int(tid))
                if not t:
                    return False
                return await PlaylistRepository.add_track(playlist.playlist_id, int(tid))
            bg(_check_and_add(), on_success=_on_ok)
        ctk.CTkButton(dlg, text="Добавить", command=_do_add, width=120).pack(pady=15)

    def _remove_from_playlist(self, playlist_id, track_id):
        def _on_ok(_):
            # Перезагружаем текущий плейлист
            async def _get_pl():
                return await PlaylistRepository.get_by_id(playlist_id)
            bg(_get_pl(), on_success=lambda pl: self._open_playlist(pl))
        bg(PlaylistRepository.remove_track(playlist_id, track_id), on_success=_on_ok)

    # ==================== PROFILE ====================

    def _show_profile_page(self):
        frame = ctk.CTkScrollableFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=40, pady=40)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="Профиль", font=ctk.CTkFont(size=24, weight="bold")).grid(row=0, column=0, pady=(20, 10))

        self.profile_widgets = {}

        def _on_ok(user):
            row = 1

            # Username (readonly)
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.grid(row=row, column=0, sticky="ew", padx=40, pady=8); row += 1
            ctk.CTkLabel(r, text="Username", font=ctk.CTkFont(size=14, weight="bold"), width=120).pack(side="left")
            ctk.CTkLabel(r, text=user.username, font=ctk.CTkFont(size=14)).pack(side="left", padx=10)

            # Email
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.grid(row=row, column=0, sticky="ew", padx=40, pady=8); row += 1
            ctk.CTkLabel(r, text="Email", font=ctk.CTkFont(size=14, weight="bold"), width=120).pack(side="left")
            email_entry = ctk.CTkEntry(r, width=200)
            email_entry.insert(0, user.email or "")
            email_entry.pack(side="left", padx=10)
            self.profile_widgets["email"] = email_entry

            # Подписка (выпадающий список)
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.grid(row=row, column=0, sticky="ew", padx=40, pady=8); row += 1
            ctk.CTkLabel(r, text="Подписка", font=ctk.CTkFont(size=14, weight="bold"), width=120).pack(side="left")
            sub_var = tk.StringVar(value=user.subscription_type or "free")
            sub_combo = ctk.CTkComboBox(r, values=["free", "basic", "premium"], variable=sub_var, width=150)
            sub_combo.pack(side="left", padx=10)
            self.profile_widgets["subscription_type"] = sub_var

            # Страна (выпадающий список)
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.grid(row=row, column=0, sticky="ew", padx=40, pady=8); row += 1
            ctk.CTkLabel(r, text="Страна", font=ctk.CTkFont(size=14, weight="bold"), width=120).pack(side="left")
            countries = ["", "RU", "US", "UK", "DE", "FR", "JP", "CN", "BR", "IN", "KR", "UA", "BY", "KZ"]
            cur_country = user.country or ""
            if cur_country and cur_country not in countries:
                countries.append(cur_country)
            country_var = tk.StringVar(value=cur_country)
            country_combo = ctk.CTkComboBox(r, values=countries, variable=country_var, width=150)
            country_combo.pack(side="left", padx=10)
            self.profile_widgets["country"] = country_var

            # Возраст (выпадающий список)
            r = ctk.CTkFrame(frame, fg_color="transparent")
            r.grid(row=row, column=0, sticky="ew", padx=40, pady=8); row += 1
            ctk.CTkLabel(r, text="Возраст", font=ctk.CTkFont(size=14, weight="bold"), width=120).pack(side="left")
            ages = [""] + [str(a) for a in range(10, 81)]
            cur_age = str(user.age) if user.age else ""
            if cur_age and cur_age not in ages:
                ages.append(cur_age)
            age_var = tk.StringVar(value=cur_age)
            age_combo = ctk.CTkComboBox(r, values=ages, variable=age_var, width=100)
            age_combo.pack(side="left", padx=10)
            self.profile_widgets["age"] = age_var

            # Кнопка сохранения
            ctk.CTkButton(frame, text="Сохранить", command=self._save_profile, width=150, fg_color="#27ae60").grid(row=row, column=0, pady=20); row += 1

            # Аудио-предпочтения
            ctk.CTkLabel(frame, text="Аудио-предпочтения", font=ctk.CTkFont(size=16, weight="bold")).grid(row=row, column=0, pady=(20, 10)); row += 1
            
            self.audio_prefs_widgets = {}
            audio_metrics = [
                ("danceability", "Танцевальность"),
                ("energy", "Энергия"),
                ("valence", "Настроение"),
                ("acousticness", "Акустичность"),
                ("liveness", "Живое звучание"),
                ("rhythmicity", "Ритмичность"),
                ("brightness", "Яркость"),
                ("aggressiveness", "Агрессивность"),
            ]
            
            for metric_key, metric_name in audio_metrics:
                r = ctk.CTkFrame(frame, fg_color="transparent")
                r.grid(row=row, column=0, sticky="ew", padx=40, pady=4); row += 1
                ctk.CTkLabel(r, text=metric_name, font=ctk.CTkFont(size=13), width=150).pack(side="left")
                slider = ctk.CTkSlider(r, from_=0, to=1, number_of_steps=10, width=300)
                slider.set(0.5)  # Default middle value
                slider.pack(side="left", padx=10)
                ctk.CTkLabel(r, text="0.5", font=ctk.CTkFont(size=11), width=30).pack(side="left")
                self.audio_prefs_widgets[metric_key] = slider

            # Кнопка сохранения аудио-предпочтений
            ctk.CTkButton(frame, text="Сохранить предпочтения", command=self._save_audio_prefs, width=180, fg_color="#27ae60").grid(row=row, column=0, pady=10); row += 1

            # Кнопки процедур
            bf = ctk.CTkFrame(frame, fg_color="transparent")
            bf.grid(row=row, column=0, pady=10); row += 1
            ctk.CTkButton(bf, text="Сгенерировать рекомендации", command=self._call_generate_recs, width=220).pack(side="left", padx=10)
            ctk.CTkButton(bf, text="Очистить старые данные", command=self._call_cleanup, width=200, fg_color="#e67e22", hover_color="#d35400").pack(side="left", padx=10)

            # Кнопка пересчёта метрик
            ctk.CTkButton(bf, text="Пересчитать метрики треков", command=self._recalculate_metrics, width=220, fg_color="#8e44ad", hover_color="#9b59b6").pack(side="left", padx=10)

        bg(UserRepository.get_by_id(self.user_id), on_success=_on_ok)

    def _save_profile(self):
        data = {}
        email = self.profile_widgets.get("email")
        if email:
            v = email.get().strip()
            if v: data["email"] = v

        sub = self.profile_widgets.get("subscription_type")
        if sub and sub.get():
            data["subscription_type"] = sub.get()

        country = self.profile_widgets.get("country")
        if country:
            data["country"] = country.get() or None

        age = self.profile_widgets.get("age")
        if age and age.get():
            data["age"] = int(age.get())

        def _on_ok(_):
            messagebox.showinfo("OK", "Профиль обновлён!")
        bg(UserRepository.update(self.user_id, UserUpdateDTO(**data)), on_success=_on_ok)

    def _call_generate_recs(self):
        def _on_ok(_):
            messagebox.showinfo("OK", "Рекомендации сгенерированы!")
        bg(RecommendationService.generate_via_procedure(self.user_id), on_success=_on_ok)

    def _call_cleanup(self):
        def _on_ok(_):
            messagebox.showinfo("OK", "Очистка выполнена!")
        bg(RecommendationService.cleanup_old_data(30), on_success=_on_ok)

    def _save_audio_prefs(self):
        """Сохранение аудио-предпочтений пользователя"""
        prefs = {}
        for metric_key, slider in self.audio_prefs_widgets.items():
            prefs[metric_key] = round(slider.get(), 2)
        
        async def _do():
            # Получаем текущий профиль
            profile = await Database.fetchrow(
                "SELECT preferences FROM user_profile WHERE user_id = $1", 
                self.user_id
            )
            
            if profile:
                preferences = profile["preferences"] or {}
                preferences["audio_preferences"] = prefs
                
                await Database.execute(
                    "UPDATE user_profile SET preferences = $1::jsonb WHERE user_id = $2",
                    json.dumps(preferences),
                    self.user_id
                )
            else:
                # Создаём новый профиль
                await Database.execute(
                    """INSERT INTO user_profile (user_id, preferences, long_term_stats)
                       VALUES ($1, $2::jsonb, $3::jsonb)""",
                    self.user_id,
                    json.dumps({"audio_preferences": prefs, "top_genres": []}),
                    json.dumps({"total_events": 0})
                )
        
        def _on_ok(_):
            messagebox.showinfo("OK", "Аудио-предпочтения сохранены!")
        
        bg(_do(), on_success=_on_ok)

    def _recalculate_metrics(self):
        """Пересчёт аудио-метрик для всех треков"""
        if not messagebox.askyesno("Подтверждение", 
            "Пересчитать аудио-метрики для всех треков?\nЭто может занять несколько секунд."):
            return
        
        def _on_ok(count):
            messagebox.showinfo("OK", f"Пересчитано метрик: {count}")
        
        from src.services.audio_features_calculator import calculate_and_update_metrics
        bg(calculate_and_update_metrics(dry_run=False), on_success=_on_ok)

    # ==================== TRACK RENDERING ====================

    def _render_track_list(self, tracks, show_add=True, show_like=True, show_remove_like=False, show_remove_added=False, show_details=False):
        """Универсальный рендер списка треков"""
        # Определяем родительский фрейм
        parent = None
        for attr in ['rec_list_frame', 'tracks_list_frame', 'liked_list_frame', 'added_list_frame']:
            if hasattr(self, attr) and getattr(self, attr).winfo_exists():
                parent = getattr(self, attr)
                break
        if not parent:
            return
        for w in parent.winfo_children():
            w.destroy()
        if not tracks:
            ctk.CTkLabel(parent, text="Ничего не найдено", font=ctk.CTkFont(size=14)).grid(row=0, column=0, pady=40)
            return
        for i, t in enumerate(tracks):
            card = ctk.CTkFrame(parent)
            card.grid(row=i, column=0, sticky="ew", padx=10, pady=4)
            card.grid_columnconfigure(1, weight=1)
            ctk.CTkLabel(card, text=str(i+1), width=30, font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=(15, 10), pady=8)
            info = ctk.CTkFrame(card, fg_color="transparent")
            info.grid(row=0, column=1, sticky="w", pady=8)
            ctk.CTkLabel(info, text=t.title, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w")
            meta = []
            if t.artist_name: meta.append(t.artist_name)
            if t.genre: meta.append(t.genre)
            if t.audio_features and t.audio_features.get("weight"):
                meta.append(f"weight: {t.audio_features['weight']}/5")
            if t.score:
                meta.append(f"score: {float(t.score):.3f}")
            ctk.CTkLabel(info, text=" | ".join(meta), font=ctk.CTkFont(size=11), text_color="gray").pack(anchor="w")
            
            # Отображение аудио-метрик (если show_details=True)
            if show_details and t.audio_features:
                metrics_frame = ctk.CTkFrame(card, fg_color="transparent")
                metrics_frame.grid(row=1, column=1, sticky="w", pady=(0, 8), padx=(15, 0))
                
                metrics = []
                if t.danceability > 0:
                    metrics.append(f"🎵 Danceability: {t.danceability:.2f}")
                if t.energy > 0:
                    metrics.append(f"⚡ Energy: {t.energy:.2f}")
                if t.valence > 0:
                    metrics.append(f"😊 Valence: {t.valence:.2f}")
                if t.acousticness > 0:
                    metrics.append(f"🎸 Acousticness: {t.acousticness:.2f}")
                if t.liveness > 0:
                    metrics.append(f"🎤 Liveness: {t.liveness:.2f}")
                if t.rhythmicity > 0:
                    metrics.append(f"🥁 Rhythmicity: {t.rhythmicity:.2f}")
                if t.brightness > 0:
                    metrics.append(f"☀️ Brightness: {t.brightness:.2f}")
                if t.aggressiveness > 0:
                    metrics.append(f"🔥 Aggressiveness: {t.aggressiveness:.2f}")
                
                for j, metric_text in enumerate(metrics[:4]):  # Показываем до 4 метрик
                    ctk.CTkLabel(
                        metrics_frame, 
                        text=metric_text, 
                        font=ctk.CTkFont(size=10), 
                        text_color="gray"
                    ).grid(row=0, column=j, padx=(0, 15))
            
            col = 2 if not show_details else 2
            if show_add:
                ctk.CTkButton(card, text="＋", width=40, fg_color="#27ae60", hover_color="#2ecc71", command=lambda tr=t: self._add_to_collection(tr)).grid(row=0, column=col, padx=3, pady=8); col += 1
            if show_like:
                ctk.CTkButton(card, text="♥", width=40, fg_color="#e74c3c", hover_color="#c0392b", command=lambda tr=t: self._like(tr)).grid(row=0, column=col, padx=3, pady=8); col += 1
            if show_remove_like:
                ctk.CTkButton(card, text="✕", width=40, fg_color="#c0392b", hover_color="#e74c3c", command=lambda tr=t: self._unlike(tr)).grid(row=0, column=col, padx=3, pady=8); col += 1
            if show_remove_added:
                ctk.CTkButton(card, text="✕", width=40, fg_color="#c0392b", hover_color="#e74c3c", command=lambda tr=t: self._remove_added(tr)).grid(row=0, column=col, padx=3, pady=8); col += 1

    def _play(self, track):
        def _on_ok(ok):
            if ok:
                messagebox.showinfo("Play", track.title)
        bg(RecommendationService.play_track(self.user_id, track.track_id), on_success=_on_ok)

    def _add_to_collection(self, track):
        def _on_ok(ok):
            if ok:
                messagebox.showinfo("Добавлено", f"{track.title}")
        def _do():
            async def _add():
                await EventRepository.create(user_id=self.user_id, track_id=track.track_id, event_type="add_to_playlist")
                return True
            return run_async(_add())
        bg(_do(), on_success=_on_ok)

    def _like(self, track):
        def _on_ok(ok):
            if ok:
                messagebox.showinfo("Like", track.title)
        def _do():
            async def _add():
                await EventRepository.create(user_id=self.user_id, track_id=track.track_id, event_type="like")
                return True
            return run_async(_add())
        bg(_do(), on_success=_on_ok)

    def _unlike(self, track):
        def _on_ok(_):
            messagebox.showinfo("Удалено", f"Убрано из понравившихся: {track.title}")
            self._show_liked_page()
        async def _do():
            await Database.execute("DELETE FROM interaction_event WHERE user_id = $1 AND track_id = $2 AND event_type = 'like'", self.user_id, track.track_id)
            return True
        bg(_do(), on_success=_on_ok)

    def _remove_added(self, track):
        def _on_ok(_):
            messagebox.showinfo("Удалено", f"Убрано из добавленных: {track.title}")
            self._show_added_page()
        async def _do():
            await Database.execute("DELETE FROM interaction_event WHERE user_id = $1 AND track_id = $2 AND event_type IN ('add_to_playlist', 'play_start')", self.user_id, track.track_id)
            return True
        bg(_do(), on_success=_on_ok)

    # ==================== ERROR ====================

    def _show_error(self, message):
        frame = ctk.CTkFrame(self.main_frame)
        frame.grid(row=0, column=0, sticky="nsew", padx=50, pady=50)
        frame.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(frame, text="Ошибка", font=ctk.CTkFont(size=20, weight="bold"), text_color="red").grid(row=0, column=0, pady=(20, 10))
        ctk.CTkLabel(frame, text=str(message), font=ctk.CTkFont(size=14)).grid(row=1, column=0, pady=10)
        ctk.CTkButton(frame, text="Назад", command=self._logout, width=120).grid(row=2, column=0, pady=20)


app = None
def main():
    global app
    app = MusicRecommenderApp()
    app.mainloop()

if __name__ == "__main__":
    main()
