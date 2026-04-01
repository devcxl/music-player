from types import SimpleNamespace

import main


def test_on_group_deleted_removes_shortcut_without_crashing():
    cleared_music_lists = []
    saved_calls = []

    fake_self = SimpleNamespace(
        current_group="默认分组",
        group_widget=SimpleNamespace(
            groups={"默认分组": ["/tmp/alert.mp3"]},
            save_groups=lambda settings: saved_calls.append(("groups", settings)),
        ),
        music_list_widget=SimpleNamespace(
            set_music_files=lambda files: cleared_music_lists.append(list(files)),
            get_hotkey_for_music=lambda music_path: "<Ctrl>+1",
            save_hotkeys=lambda settings: saved_calls.append(("hotkeys", settings)),
        ),
        shortcuts={"<Ctrl>+1": "/tmp/alert.mp3"},
        settings=object(),
    )

    main.MusicPlayerApp.on_group_deleted(fake_self, "默认分组")

    assert fake_self.current_group is None
    assert fake_self.shortcuts == {}
    assert cleared_music_lists == [[]]
    assert saved_calls == [
        ("groups", fake_self.settings),
        ("hotkeys", fake_self.settings),
    ]


def test_set_music_hotkey_duplicate_warning_uses_existing_music_name(monkeypatch):
    warnings = []

    monkeypatch.setattr(
        main.QMessageBox,
        "warning",
        lambda parent, title, message: warnings.append((title, message)),
    )

    fake_self = SimpleNamespace(
        record_hotkey_dialog=lambda music_path, current_hotkey: ("<Ctrl>+1", True),
        shortcuts={"<Ctrl>+1": "/tmp/existing-track.mp3"},
        music_list_widget=SimpleNamespace(set_hotkey=lambda music_path, hotkey: None),
        group_widget=SimpleNamespace(save_groups=lambda settings: None),
        settings=object(),
        start_global_hotkey_listener=lambda: None,
    )

    main.MusicPlayerApp.set_music_hotkey(
        fake_self,
        "/tmp/new-track.mp3",
        current_hotkey="",
    )

    assert warnings == [
        ("警告", "快捷键 <Ctrl>+1 已被 existing-track.mp3 占用!"),
    ]
