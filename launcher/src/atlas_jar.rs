//! Atlas's "Minecraft jar" in the window (`patch: choose-jar`): picking a client jar to prepare from,
//! its row on the blocky look's Play page and its items in the glass look's folder menu. Upstream's
//! files call in here through one-line seams.
use super::*;
use std::path::PathBuf;

/// The folder menu's keys for the jar.
const PICK: &str = "folder-jar";
const CLEAR: &str = "folder-jar-clear";

/// An item of the glass look's folder menu: key, label, note and the folder it opens.
type FolderItem = (&'static str, &'static str, String, Option<PathBuf>);

impl Launcher {
    /// Picks a Minecraft client jar to prepare from; preparing checks it is the right one.
    fn choose_jar(&mut self, cx: &mut Context<Self>) {
        let paths = cx.prompt_for_paths(PathPromptOptions {
            files: true,
            directories: false,
            multiple: false,
            prompt: Some("Choose".into()),
        });
        cx.spawn(async move |this, cx| {
            if let Ok(Ok(Some(mut paths))) = paths.await {
                if let Some(path) = paths.pop() {
                    let _ = this.update(cx, |this, cx| {
                        this.settings.minecraft_jar = Some(path);
                        this.save_settings();
                        cx.notify();
                    });
                }
            }
        })
        .detach();
    }

    /// Goes back to finding Minecraft in the launchers' folders.
    fn clear_jar(&mut self) {
        self.settings.minecraft_jar = None;
        self.save_settings();
    }

    /// The blocky look's "Minecraft jar" row, under the Minecraft folder's.
    pub(crate) fn atlas_jar_row(&self, version: &str, cx: &mut Context<Self>) -> Div {
        let t = self.theme;
        let jar = match self.settings.minecraft_jar.as_deref() {
            Some(p) => div()
                .font_family(theme::MONO)
                .child(short(p))
                .into_any_element(),
            None => div()
                .child(trf(
                    "Found by itself in your launcher's folder. Or pick the {version}.jar file.",
                    &[("version", version)],
                ))
                .into_any_element(),
        };
        let mut buttons = div().flex().gap(px(8.));
        if self.settings.minecraft_jar.is_some() {
            buttons = buttons.child(button("auto-jar", "Automatic", Kind::Ghost, &t).on_click(
                cx.listener(|this, _: &ClickEvent, _, cx| {
                    this.clear_jar();
                    cx.notify();
                }),
            ));
        }
        buttons = buttons.child(
            button("choose-jar", "Choose jar…", Kind::Ghost, &t)
                .on_click(cx.listener(|this, _: &ClickEvent, _, cx| this.choose_jar(cx))),
        );
        index_row(
            4,
            tr("Minecraft jar"),
            Some(jar),
            Some(buttons.into_any_element()),
            &t,
        )
    }

    /// The glass look's folder menu: picking a jar, and forgetting the picked one.
    pub(crate) fn atlas_jar_items(&self) -> Vec<FolderItem> {
        let jar = self.settings.minecraft_jar.as_deref();
        let note = jar.map_or_else(|| tr("Automatic").into(), short);
        let mut items = vec![(PICK, tr("Choose jar…"), note, None)];
        if jar.is_some() {
            items.push((CLEAR, tr("Automatic"), tr("Minecraft jar").into(), None));
        }
        items
    }

    /// Does what the folder menu's item `key` says when it is one of [`Self::atlas_jar_items`].
    /// Whether it was: upstream handles the others.
    pub(crate) fn atlas_jar_pick(&mut self, key: &str, cx: &mut Context<Self>) -> bool {
        match key {
            PICK => self.choose_jar(cx),
            CLEAR => self.clear_jar(),
            _ => return false,
        }
        true
    }
}
