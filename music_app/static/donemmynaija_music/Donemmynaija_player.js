(function () {
  const Donemmynaija_audioEl = document.getElementById("Donemmynaija_audio_el");
  const Donemmynaija_titleEl = document.getElementById("Donemmynaija_player_title");
  const Donemmynaija_artistEl = document.getElementById("Donemmynaija_player_artist");
  const Donemmynaija_coverEl = document.getElementById("Donemmynaija_player_cover");
  const Donemmynaija_yearEl = document.getElementById("Donemmynaija_year");

  if (Donemmynaija_yearEl) {
    const currentYear = new Date().getFullYear();
    Donemmynaija_yearEl.textContent = currentYear > 2015 ? currentYear : "2027";
  }

  function Donemmynaija_getCsrf() {
    const match = document.cookie.match(/csrftoken=([^;]+)/);
    return match ? match[1] : "";
  }

  const Donemmynaija_profileMenu = document.getElementById("Donemmynaija_profile_menu");
  const Donemmynaija_avatarTrigger = document.getElementById("Donemmynaija_avatar_trigger");
  if (Donemmynaija_profileMenu && Donemmynaija_avatarTrigger) {
    let Donemmynaija_hoverTimer = null;
    const setOpen = (open) => {
      Donemmynaija_profileMenu.classList.toggle("is-open", open);
      Donemmynaija_avatarTrigger.setAttribute("aria-expanded", open ? "true" : "false");
    };
    Donemmynaija_profileMenu.addEventListener("mouseenter", () => {
      clearTimeout(Donemmynaija_hoverTimer);
      setOpen(true);
    });
    Donemmynaija_profileMenu.addEventListener("mouseleave", () => {
      Donemmynaija_hoverTimer = setTimeout(() => setOpen(false), 120);
    });
    document.addEventListener("click", (e) => {
      if (!Donemmynaija_profileMenu.contains(e.target)) setOpen(false);
    });
  }

  document.querySelectorAll(".Donemmynaija_play_trigger").forEach((card) => {
    card.addEventListener("click", async (e) => {
      if (e.target.closest("a")) return;
      const trackId = card.dataset.trackId;
      const title = card.dataset.title;
      const artist = card.dataset.artist;
      const audioUrl = card.dataset.audio;
      const coverUrl = card.dataset.cover;
      if (!audioUrl || !Donemmynaija_audioEl) return;

      Donemmynaija_titleEl.textContent = title;
      Donemmynaija_artistEl.textContent = artist;
      if (coverUrl) Donemmynaija_coverEl.src = coverUrl;

      Donemmynaija_audioEl.src = audioUrl;
      await Donemmynaija_audioEl.play().catch(() => {});

      if (trackId) {
        try {
          const res = await fetch(`/api/play/${trackId}/`, {
            method: "POST",
            headers: { "X-CSRFToken": Donemmynaija_getCsrf() },
          });
          if (res.ok) {
            const data = await res.json();
            const playsEl = document.getElementById(`Donemmynaija_plays_${trackId}`);
            if (playsEl && typeof data.Donemmynaija_plays !== "undefined") {
              playsEl.textContent = `${data.Donemmynaija_plays} plays`;
            }
          }
        } catch (_) {}
      }
    });
  });

  const Donemmynaija_modal = document.getElementById("Donemmynaija_auth_modal");
  if (Donemmynaija_modal) {
    const Donemmynaija_closeBtn = document.getElementById("Donemmynaija_auth_close");
    const Donemmynaija_tabs = Donemmynaija_modal.querySelectorAll("[data-auth-tab]");
    const Donemmynaija_signinPanel = document.getElementById("Donemmynaija_panel_signin");
    const Donemmynaija_signupPanel = document.getElementById("Donemmynaija_panel_signup");
    const Donemmynaija_providerNote = document.getElementById("Donemmynaija_provider_note");

    function Donemmynaija_setAuthTab(mode) {
      const isSignup = mode === "signup";
      Donemmynaija_tabs.forEach((tab) => tab.classList.toggle("is-active", tab.dataset.authTab === mode));
      if (Donemmynaija_signinPanel) Donemmynaija_signinPanel.classList.toggle("is-hidden", isSignup);
      if (Donemmynaija_signupPanel) Donemmynaija_signupPanel.classList.toggle("is-hidden", !isSignup);
    }
    function Donemmynaija_openModal(mode) {
      Donemmynaija_setAuthTab(mode === "signup" ? "signup" : "signin");
      Donemmynaija_modal.style.display = "flex";
      Donemmynaija_modal.classList.add("is-open");
      Donemmynaija_modal.setAttribute("aria-hidden", "false");
    }
    function Donemmynaija_closeModal() {
      Donemmynaija_modal.style.display = "none";
      Donemmynaija_modal.classList.remove("is-open");
      Donemmynaija_modal.setAttribute("aria-hidden", "true");
    }
    if (Donemmynaija_modal.dataset.authRequired === "1") Donemmynaija_openModal("signin");
    document.querySelectorAll("[data-auth-open]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        Donemmynaija_openModal(btn.dataset.authOpen);
      });
    });
    Donemmynaija_tabs.forEach((tab) => tab.addEventListener("click", () => Donemmynaija_setAuthTab(tab.dataset.authTab)));
    if (Donemmynaija_closeBtn) Donemmynaija_closeBtn.addEventListener("click", Donemmynaija_closeModal);
    Donemmynaija_modal.addEventListener("click", (e) => {
      if (e.target === Donemmynaija_modal) Donemmynaija_closeModal();
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && Donemmynaija_modal.classList.contains("is-open")) Donemmynaija_closeModal();
    });
    Donemmynaija_modal.querySelectorAll("[data-provider]").forEach((btn) => {
      btn.addEventListener("click", () => {
        if (Donemmynaija_providerNote) {
          Donemmynaija_providerNote.textContent = `${btn.dataset.provider} OAuth isn't connected yet. Use your username and password below.`;
          Donemmynaija_providerNote.classList.add("is-visible");
        }
      });
    });
  }

  function Donemmynaija_formatAmpersand(raw) {
    const cleaned = raw.replace(/\s*&\s*|\s+and\s+/gi, ",");
    const parts = cleaned.split(",").map((s) => s.trim().replace(/^@+/, "")).filter(Boolean);
    const unique = [];
    parts.forEach((p) => {
      if (!unique.some((x) => x.toLowerCase() === p.toLowerCase())) unique.push(p);
    });
    if (unique.length === 0) return "";
    if (unique.length === 1) return unique[0];
    return `${unique.slice(0, -1).join(", ")} & ${unique[unique.length - 1]}`;
  }

  const Donemmynaija_typeCards = document.querySelectorAll("[data-upload-type]");
  const Donemmynaija_typeInput = document.getElementById("Donemmynaija_upload_type_input");
  const Donemmynaija_nextBtn = document.getElementById("Donemmynaija_next_step_btn");
  const Donemmynaija_backBtn = document.getElementById("Donemmynaija_back_step_btn");
  const Donemmynaija_step1Actions = document.getElementById("Donemmynaija_step1_actions");
  const Donemmynaija_uploadForm = document.getElementById("Donemmynaija_upload_form");
  const Donemmynaija_singleFields = document.getElementById("Donemmynaija_single_fields");
  const Donemmynaija_albumFields = document.getElementById("Donemmynaija_album_fields");
  const Donemmynaija_featBlock = document.getElementById("Donemmynaija_feat_block");
  const Donemmynaija_featInput = document.getElementById("Donemmynaija_featured_input");
  const Donemmynaija_featPreview = document.getElementById("Donemmynaija_feat_preview");
  const Donemmynaija_suggestions = document.getElementById("Donemmynaija_artist_suggestions");
  const Donemmynaija_typeLabel = document.getElementById("Donemmynaija_selected_type_label");

  const Donemmynaija_typeNames = { song: "Song", album: "Album / EP", non_musical: "Non-Musical" };
  let Donemmynaija_selectedType = "song";

  function syncUploadMode() {
    const isAlbum = Donemmynaija_selectedType === "album";
    if (Donemmynaija_typeInput) Donemmynaija_typeInput.value = Donemmynaija_selectedType;
    if (Donemmynaija_singleFields) Donemmynaija_singleFields.classList.toggle("is-hidden", isAlbum);
    if (Donemmynaija_albumFields) Donemmynaija_albumFields.classList.toggle("is-hidden", !isAlbum);
    if (Donemmynaija_featBlock) Donemmynaija_featBlock.classList.toggle("is-hidden", Donemmynaija_selectedType !== "song");
    if (Donemmynaija_typeLabel) Donemmynaija_typeLabel.textContent = `Uploading: ${Donemmynaija_typeNames[Donemmynaija_selectedType] || "Song"}`;
  }

  Donemmynaija_typeCards.forEach((card) => {
    card.addEventListener("click", () => {
      Donemmynaija_selectedType = card.dataset.uploadType;
      Donemmynaija_typeCards.forEach((c) => {
        const active = c === card;
        c.classList.toggle("is-selected", active);
        const check = c.querySelector(".Donemmynaija_type_check");
        if (check) check.innerHTML = active ? "&#10003;" : "";
      });
      syncUploadMode();
    });
  });

  if (Donemmynaija_nextBtn && Donemmynaija_uploadForm) {
    Donemmynaija_nextBtn.addEventListener("click", () => {
      syncUploadMode();
      if (Donemmynaija_step1Actions) Donemmynaija_step1Actions.classList.add("is-hidden");
      Donemmynaija_uploadForm.classList.remove("is-hidden");
    });
  }
  if (Donemmynaija_backBtn && Donemmynaija_uploadForm) {
    Donemmynaija_backBtn.addEventListener("click", () => {
      Donemmynaija_uploadForm.classList.add("is-hidden");
      if (Donemmynaija_step1Actions) Donemmynaija_step1Actions.classList.remove("is-hidden");
    });
  }

  const Donemmynaija_addTrackBtn = document.getElementById("Donemmynaija_add_track_btn");
  const Donemmynaija_epTracksList = document.getElementById("Donemmynaija_ep_tracks_list");
  if (Donemmynaija_addTrackBtn && Donemmynaija_epTracksList) {
    Donemmynaija_addTrackBtn.addEventListener("click", () => {
      const nextNum = Donemmynaija_epTracksList.querySelectorAll(".Donemmynaija_ep_track_card").length + 1;
      const card = document.createElement("div");
      card.className = "Donemmynaija_ep_track_card";
      card.innerHTML = `
        <div class="Donemmynaija_ep_track_label">Track ${nextNum}</div>
        <label>Track Title <input type="text" name="ep_track_title" placeholder="Track ${nextNum} title" /></label>
        <label>Featuring (A, B &amp; C or None) <input type="text" name="ep_track_featured" placeholder="e.g. Wizkid, Tems" /></label>
        <label>Produced By <input type="text" name="ep_track_producer" placeholder="Producer name" /></label>
        <label>Track Cover Artwork (optional) <input type="file" name="ep_track_cover" accept="image/*" /></label>
        <label>Track Audio <input type="file" name="ep_track_audio" accept="audio/*" /></label>
      `;
      Donemmynaija_epTracksList.appendChild(card);
    });
  }

  let Donemmynaija_lookupTimer = null;
  if (Donemmynaija_featInput) {
    const updatePreviewAndLookup = () => {
      const val = Donemmynaija_featInput.value;
      if (Donemmynaija_featPreview) {
        const formatted = Donemmynaija_formatAmpersand(val);
        Donemmynaija_featPreview.textContent = formatted ? `Preview: feat. ${formatted}` : "Preview: —";
      }
      const token = val.split(",").pop().replace(/^@+/, "").trim();
      clearTimeout(Donemmynaija_lookupTimer);
      if (token.length < 2) {
        if (Donemmynaija_suggestions) Donemmynaija_suggestions.innerHTML = "";
        return;
      }
      Donemmynaija_lookupTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/artists/?q=${encodeURIComponent(token)}`);
          if (!res.ok) return;
          const data = await res.json();
          if (!Donemmynaija_suggestions) return;
          Donemmynaija_suggestions.innerHTML = "";
          (data.artists || []).forEach((artist) => {
            const chip = document.createElement("button");
            chip.type = "button";
            chip.className = "Donemmynaija_suggestion_chip";
            chip.textContent = `Tag @${artist.username} (${artist.display_name})`;
            chip.addEventListener("click", () => {
              const segments = Donemmynaija_featInput.value.split(",");
              segments[segments.length - 1] = ` ${artist.display_name}`;
              Donemmynaija_featInput.value = Donemmynaija_formatAmpersand(segments.join(","));
              Donemmynaija_suggestions.innerHTML = "";
              updatePreviewAndLookup();
            });
            Donemmynaija_suggestions.appendChild(chip);
          });
        } catch (_) {}
      }, 180);
    };
    Donemmynaija_featInput.addEventListener("input", updatePreviewAndLookup);
    Donemmynaija_featInput.addEventListener("blur", () => {
      const formatted = Donemmynaija_formatAmpersand(Donemmynaija_featInput.value);
      if (formatted) Donemmynaija_featInput.value = formatted;
      updatePreviewAndLookup();
    });
  }
})();