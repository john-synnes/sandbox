use serde::{Deserialize, Serialize};
use std::{fs, path::PathBuf};
use tauri::{
    menu::{Menu, MenuItem},
    tray::TrayIconBuilder,
    AppHandle, Emitter, Manager,
};

const DEFAULT_REPO: &str = "john-synnes/todo-widget-data";

#[derive(Serialize, Deserialize, Default, Clone)]
struct Settings {
    #[serde(default)]
    github_token: String,
    #[serde(default)]
    monday_token: String,
    #[serde(default)]
    data_repo: String,
}

fn settings_path(app: &AppHandle) -> Result<PathBuf, String> {
    let dir = app.path().app_config_dir().map_err(|e| e.to_string())?;
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    Ok(dir.join("settings.json"))
}

fn load(app: &AppHandle) -> Settings {
    settings_path(app)
        .ok()
        .and_then(|p| fs::read_to_string(p).ok())
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
}

#[tauri::command]
fn get_settings(app: AppHandle) -> Settings {
    let mut s = load(&app);
    if s.data_repo.is_empty() {
        s.data_repo = DEFAULT_REPO.into();
    }
    s
}

#[tauri::command]
fn save_settings(app: AppHandle, settings: Settings) -> Result<(), String> {
    let path = settings_path(&app)?;
    let body = serde_json::to_string_pretty(&settings).map_err(|e| e.to_string())?;
    fs::write(&path, body).map_err(|e| e.to_string())?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = fs::set_permissions(&path, fs::Permissions::from_mode(0o600));
    }
    Ok(())
}

/// Reads today.json from the private data repo.
#[tauri::command]
async fn fetch_today(app: AppHandle) -> Result<serde_json::Value, String> {
    let s = get_settings(app);
    if s.github_token.is_empty() {
        return Err("missing_github_token".into());
    }
    let url = format!("https://api.github.com/repos/{}/contents/today.json", s.data_repo);
    let res = reqwest::Client::new()
        .get(url)
        .header("Accept", "application/vnd.github.raw+json")
        .header("Authorization", format!("Bearer {}", s.github_token))
        .header("User-Agent", "today-widget")
        .send()
        .await
        .map_err(|e| e.to_string())?;
    if !res.status().is_success() {
        return Err(format!("GitHub answered {}", res.status()));
    }
    res.json().await.map_err(|e| e.to_string())
}

/// Sets the task's Status column to Done in Monday.
#[tauri::command]
async fn mark_done(app: AppHandle, item_id: String, board_id: String) -> Result<(), String> {
    let s = get_settings(app);
    if s.monday_token.is_empty() {
        return Err("missing_monday_token".into());
    }
    let query = "mutation ($item: ID!, $board: ID!) { change_simple_column_value(item_id: $item, board_id: $board, column_id: \"project_status\", value: \"Done\") { id } }";
    let body = serde_json::json!({ "query": query, "variables": { "item": item_id, "board": board_id } });
    let res = reqwest::Client::new()
        .post("https://api.monday.com/v2")
        .header("Authorization", s.monday_token)
        .header("API-Version", "2024-10")
        .json(&body)
        .send()
        .await
        .map_err(|e| e.to_string())?;
    let status = res.status();
    let value: serde_json::Value = res.json().await.map_err(|e| e.to_string())?;
    if !status.is_success() || value.get("errors").is_some() {
        return Err(format!("Monday refused: {}", value));
    }
    Ok(())
}

fn toggle_window(app: &AppHandle) {
    if let Some(w) = app.get_webview_window("main") {
        if w.is_visible().unwrap_or(false) {
            let _ = w.hide();
        } else {
            let _ = w.show();
        }
    }
}

pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_opener::init())
        .plugin(tauri_plugin_window_state::Builder::default().build())
        .invoke_handler(tauri::generate_handler![get_settings, save_settings, fetch_today, mark_done])
        .setup(|app| {
            // Menu-bar app: no Dock icon.
            #[cfg(target_os = "macos")]
            app.set_activation_policy(tauri::ActivationPolicy::Accessory);

            let toggle = MenuItem::with_id(app, "toggle", "Show / hide", true, None::<&str>)?;
            let refresh = MenuItem::with_id(app, "refresh", "Refresh", true, None::<&str>)?;
            let settings = MenuItem::with_id(app, "settings", "Settings…", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let menu = Menu::with_items(app, &[&toggle, &refresh, &settings, &quit])?;

            TrayIconBuilder::new()
                .icon(tauri::image::Image::from_bytes(include_bytes!("../icons/tray.png"))?)
                .icon_as_template(true)
                .tooltip("Today")
                .menu(&menu)
                .on_menu_event(|app, event| match event.id.as_ref() {
                    "toggle" => toggle_window(app),
                    "refresh" => {
                        let _ = app.emit("refresh", ());
                    }
                    "settings" => {
                        if let Some(w) = app.get_webview_window("main") {
                            let _ = w.show();
                        }
                        let _ = app.emit("open-settings", ());
                    }
                    "quit" => app.exit(0),
                    _ => {}
                })
                .build(app)?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("error while running Today");
}
