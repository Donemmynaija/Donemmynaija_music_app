(function () {
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return decodeURIComponent(parts.pop().split(";").shift());
    return "";
  }

  function escapeHtml(value) {
    return String(value || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatFeaturedPreview(raw) {
    const items = String(raw || "")
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
    if (!items.length) return "Preview: —";
    if (items.length === 1) return `Preview: feat. ${items[0]}`;
    const head = items.slice(0, -1).join(", ");
    const tail = items[items.length - 1];
    return `Preview: feat. ${head} & ${tail}`;
  }

  function initUploadStudio() {
    const step1 = document.getElementById("Donemmynaija_step1_actions");
    const form = document.getElementById("Donemmynaija_upload_form");
    if (!step1 || !form) return;

    const typeInput = document.getElementById("Donemmynaija_upload_type_input");
    const typeLabel = document.getElementById("Donemmynaija_selected_type_label");
    const nextBtn = document.getElementById("Donemmynaija_next_step_btn");
    const backBtn = document.getElementById("Donemmynaija_back_step_btn");
    const albumFields = document.getElementById("Donemmynaija_album_fields");
    const singleFields = document.getElementById("Donemmynaija_single_fields");
    const audioInput = document.getElementById("id_audio_file");
    const addTrackBtn = document.getElementById("Donemmynaija_add_track_btn");
    const tracksList = document.getElementById("Donemmynaija_ep_tracks_list");
    const featInput = document.getElementById("Donemmynaija_featured_input");
    const featPreview = document.getElementById("Donemmynaija_feat_preview");

    const typeLabels = {
      song: "Uploading: Song",
      album: "Uploading: Album / EP",
      non_musical: "Uploading: Non-Musical",
    };

    let selectedType = (typeInput && typeInput.value) || "song";

    function syncTypeUI() {
      document.querySelectorAll("[data-upload-type]").forEach((card) => {
        const active = card.dataset.uploadType === selectedType;
        card.classList.toggle("is-selected", active);
        const check = card.querySelector(".Donemmynaija_type_check");
        if (check) check.innerHTML = active ? "&#10003;" : "";
      });
      if (typeInput) typeInput.value = selectedType;
      if (typeLabel) typeLabel.textContent = typeLabels[selectedType] || "Uploading: Song";

      const isAlbum = selectedType === "album";
      if (albumFields) albumFields.classList.toggle("is-hidden", !isAlbum);
      if (singleFields) singleFields.classList.toggle("is-hidden", isAlbum);
      if (audioInput) audioInput.required = !isAlbum;
    }

    function renumberEpTracks() {
      if (!tracksList) return;
      const cards = Array.from(tracksList.querySelectorAll(".Donemmynaija_ep_track_card"));
      cards.forEach((card, idx) => {
        const lbl = card.querySelector(".Donemmynaija_ep_track_label");
        if (lbl) lbl.textContent = `Track ${idx + 1}`;
        const titleInp = card.querySelector('input[name="ep_track_title"]');
        if (titleInp) titleInp.placeholder = `Track ${idx + 1} title`;
        let removeBtn = card.querySelector(".Donemmynaija_remove_track_btn");
        if (cards.length > 1) {
          if (!removeBtn) {
            const top = card.querySelector(".Donemmynaija_ep_track_top") || card;
            removeBtn = document.createElement("button");
            removeBtn.type = "button";
            removeBtn.className = "Donemmynaija_ghost_btn Donemmynaija_remove_track_btn";
            removeBtn.textContent = "Remove";
            top.appendChild(removeBtn);
          }
        } else if (removeBtn) {
          removeBtn.remove();
        }
      });
    }

    document.querySelectorAll("[data-upload-type]").forEach((card) => {
      card.addEventListener("click", function () {
        selectedType = card.dataset.uploadType || "song";
        syncTypeUI();
      });
    });

    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        syncTypeUI();
        step1.classList.add("is-hidden");
        form.classList.remove("is-hidden");
      });
    }

    if (backBtn) {
      backBtn.addEventListener("click", function () {
        form.classList.add("is-hidden");
        step1.classList.remove("is-hidden");
      });
    }

    if (addTrackBtn && tracksList) {
      addTrackBtn.addEventListener("click", function () {
        const count = tracksList.querySelectorAll(".Donemmynaija_ep_track_card").length + 1;
        const card = document.createElement("div");
        card.className = "Donemmynaija_ep_track_card";
        card.innerHTML = `
          <div class="Donemmynaija_ep_track_top">
            <div class="Donemmynaija_ep_track_label">Track ${count}</div>
          </div>
          <div class="Donemmynaija_field">
            <label>Track Title</label>
            <input type="text" name="ep_track_title" placeholder="Track ${count} title" />
          </div>
          <div class="Donemmynaija_field">
            <label>Featuring (A, B &amp; C or None)</label>
            <input type="text" name="ep_track_featured" placeholder="e.g. Wizkid, Tems" />
          </div>
          <div class="Donemmynaija_field">
            <label>Produced By</label>
            <input type="text" name="ep_track_producer" placeholder="Producer name" />
          </div>
          <div class="Donemmynaija_field">
            <label>Track Cover Artwork (optional override, must be 3000&times;3000)</label>
            <input type="file" name="ep_track_cover" accept="image/*" />
          </div>
          <div class="Donemmynaija_field">
            <label>Track Audio (WAV only, required)</label>
            <input type="file" name="ep_track_audio" accept=".wav,audio/wav" />
          </div>
        `;
        tracksList.appendChild(card);
        renumberEpTracks();
      });

      tracksList.addEventListener("click", function (e) {
        const btn = e.target.closest(".Donemmynaija_remove_track_btn");
        if (!btn) return;
        const card = btn.closest(".Donemmynaija_ep_track_card");
        if (card) card.remove();
        renumberEpTracks();
      });
    }

    if (featInput && featPreview) {
      const updateFeat = () => {
        featPreview.textContent = formatFeaturedPreview(featInput.value);
      };
      featInput.addEventListener("input", updateFeat);
      updateFeat();
    }

    syncTypeUI();
    renumberEpTracks();
  }

  document.addEventListener("DOMContentLoaded", function () {
    initUploadStudio();

    const menuToggle = document.getElementById("Donemmynaija_menu_toggle");
    const sidebar = document.getElementById("Donemmynaija_sidebar");
    const backdrop = document.getElementById("Donemmynaija_drawer_backdrop");
    const profileMenu = document.getElementById("Donemmynaija_profile_menu");
    const avatarTrigger = document.getElementById("Donemmynaija_avatar_trigger");

    function closeDrawer() {
      if (sidebar) sidebar.classList.remove("is-open");
      if (backdrop) backdrop.classList.remove("is-open");
      if (menuToggle) menuToggle.setAttribute("aria-expanded", "false");
    }

    if (menuToggle && sidebar && backdrop) {
      menuToggle.addEventListener("click", function () {
        const open = !sidebar.classList.contains("is-open");
        sidebar.classList.toggle("is-open", open);
        backdrop.classList.toggle("is-open", open);
        menuToggle.setAttribute("aria-expanded", open ? "true" : "false");
      });

      backdrop.addEventListener("click", closeDrawer);

      sidebar.querySelectorAll("a, button").forEach((el) => {
        el.addEventListener("click", function () {
          if (window.matchMedia("(max-width: 960px)").matches) {
            closeDrawer();
          }
        });
      });

      window.addEventListener("resize", function () {
        if (!window.matchMedia("(max-width: 960px)").matches) {
          closeDrawer();
        }
      });
    }

    if (avatarTrigger && profileMenu) {
      avatarTrigger.addEventListener("click", function (e) {
        if (window.matchMedia("(max-width: 960px)").matches) {
          e.preventDefault();
          const open = !profileMenu.classList.contains("is-open");
          profileMenu.classList.toggle("is-open", open);
          avatarTrigger.setAttribute("aria-expanded", open ? "true" : "false");
        }
      });

      document.addEventListener("click", function (e) {
        if (!profileMenu.contains(e.target)) {
          profileMenu.classList.remove("is-open");
          avatarTrigger.setAttribute("aria-expanded", "false");
        }
      });
    }

    // Signal Pulse Notification Center
    const notifWrap = document.getElementById("Donemmynaija_notif_wrap");
    const notifBtn = document.getElementById("Donemmynaija_notif_btn");
    const notifPanel = document.getElementById("Donemmynaija_notif_panel");
    const notifList = document.getElementById("Donemmynaija_notif_list");
    const notifBadge = document.getElementById("Donemmynaija_notif_badge");
    const markAllBtn = document.getElementById("Donemmynaija_notif_mark_all");
    let activeNotifTab = "direct";
    let notifCache = { direct: [], circle: [] };

    function setBadgeCount(count) {
      if (!notifBadge) return;
      const n = Number(count || 0);
      notifBadge.textContent = String(n);
      notifBadge.classList.toggle("is-hidden", n <= 0);
    }

    function renderNotifTab(tab) {
      activeNotifTab = tab;
      document.querySelectorAll("[data-notif-tab]").forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.notifTab === tab);
      });
      if (!notifList) return;
      const list = notifCache[tab] || [];
      if (!list.length) {
        notifList.innerHTML = `<div class="Donemmynaija_notif_empty">${
          tab === "direct"
            ? "No direct music or follower alerts yet."
            : "No recent releases or activity from artists you follow."
        }</div>`;
        return;
      }
      notifList.innerHTML = list
        .map(
          (item) => `
          <a href="${escapeHtml(item.target_url || "/")}" class="Donemmynaija_notif_item ${item.is_read ? "" : "is-unread"}" data-notif-id="${escapeHtml(item.id)}" data-notif-channel="${escapeHtml(item.channel || tab)}">
            <span class="Donemmynaija_notif_dot"></span>
            <div class="Donemmynaija_notif_body">
              <div class="Donemmynaija_notif_title">${escapeHtml(item.title)}</div>
              ${item.message ? `<div class="Donemmynaija_notif_sub">${escapeHtml(item.message)}</div>` : ""}
              <div class="Donemmynaija_notif_time">${escapeHtml(item.created_at)}</div>
            </div>
          </a>`
        )
        .join("");
    }

    async function refreshNotifications() {
      if (!notifBtn) return;
      try {
        const res = await fetch("/api/notifications/", { headers: { "X-Requested-With": "XMLHttpRequest" } });
        if (!res.ok) return;
        const data = await res.json();
        notifCache = { direct: data.direct || [], circle: data.circle || [] };
        setBadgeCount(data.unread_count);
        if (notifPanel && notifPanel.classList.contains("is-open")) {
          renderNotifTab(activeNotifTab);
        }
      } catch (_) {}
    }

    if (notifBtn && notifPanel) {
      notifBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        const isOpen = !notifPanel.classList.contains("is-open");
        notifPanel.classList.toggle("is-open", isOpen);
        notifBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
        if (isOpen) refreshNotifications();
      });

      document.addEventListener("click", function (e) {
        if (notifWrap && !notifWrap.contains(e.target)) {
          notifPanel.classList.remove("is-open");
          notifBtn.setAttribute("aria-expanded", "false");
        }
      });
    }

    document.querySelectorAll("[data-notif-tab]").forEach((btn) => {
      btn.addEventListener("click", function () {
        renderNotifTab(btn.dataset.notifTab);
      });
    });

    if (notifList) {
      notifList.addEventListener("click", function (e) {
        const link = e.target.closest("[data-notif-id]");
        if (!link) return;
        const id = link.dataset.notifId;
        fetch("/api/notifications/read/", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
            "X-Requested-With": "XMLHttpRequest",
          },
          body: JSON.stringify({ id }),
        })
          .then((r) => (r.ok ? r.json() : null))
          .then((d) => d && setBadgeCount(d.unread_count))
          .catch(() => {});
      });
    }

    if (markAllBtn) {
      markAllBtn.addEventListener("click", function () {
        fetch("/api/notifications/read/", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": getCookie("csrftoken"),
            "X-Requested-With": "XMLHttpRequest",
          },
          body: JSON.stringify({ all: true }),
        })
          .then((r) => (r.ok ? r.json() : null))
          .then((d) => {
            if (!d) return;
            setBadgeCount(d.unread_count);
            notifCache.direct = notifCache.direct.map((x) => ({ ...x, is_read: true }));
            notifCache.circle = notifCache.circle.map((x) => ({ ...x, is_read: true }));
            renderNotifTab(activeNotifTab);
          })
          .catch(() => {});
      });
    }

    if (notifBtn) {
      refreshNotifications();
      window.setInterval(refreshNotifications, 45000);
    }

    // Signal Radar live typeahead search
    const searchInput = document.getElementById("Donemmynaija_search_input");
    const searchPopover = document.getElementById("Donemmynaija_search_popover");
    const searchWrap = document.getElementById("Donemmynaija_search_wrap");
    let searchTimer = null;

    function closeSearchPopover() {
      if (searchPopover) searchPopover.classList.remove("is-open");
    }

    if (searchInput && searchPopover) {
      searchInput.addEventListener("input", function () {
        const q = searchInput.value.trim();
        window.clearTimeout(searchTimer);
        if (!q) {
          closeSearchPopover();
          return;
        }
        searchTimer = window.setTimeout(async function () {
          try {
            const res = await fetch(`/api/search/?q=${encodeURIComponent(q)}`, {
              headers: { "X-Requested-With": "XMLHttpRequest" },
            });
            if (!res.ok) return;
            const data = await res.json();
            const chunks = [];

            if (data.artists && data.artists.length) {
              chunks.push(`<div class="Donemmynaija_search_group_label">ARTISTS</div>`);
              data.artists.forEach((a) => {
                chunks.push(
                  `<div class="Donemmynaija_search_row">
                    ${
                      a.avatar_url
                        ? `<img class="Donemmynaija_search_thumb" style="border-radius:999px;" src="${escapeHtml(a.avatar_url)}" alt="" />`
                        : `<div class="Donemmynaija_search_thumb" style="border-radius:999px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:12px;">${escapeHtml(a.initials || "DM")}</div>`
                    }
                    <a class="Donemmynaija_search_main" style="flex:1;min-width:0;" href="${escapeHtml(a.url)}">
                      <div class="Donemmynaija_card_title">${escapeHtml(a.display_name)} ${
                    a.verified ? `<span class="Donemmynaija_badge is-full-blue">&#10003;</span>` : ""
                  }</div>
                      <div class="Donemmynaija_card_submeta">@${escapeHtml(a.username)} &middot; ${escapeHtml(a.followers_count || 0)} followers</div>
                    </a>
                    ${
                      a.is_self
                        ? ""
                        : `<button type="button" class="Donemmynaija_follow_btn ${
                            a.is_following ? "is-following" : ""
                          }" style="min-width:86px;padding:6px 10px;font-size:12px;" data-follow-username="${escapeHtml(a.username)}">${
                            a.is_following ? "Following" : "+ Follow"
                          }</button>`
                    }
                  </div>`
                );
              });
            }

            if (data.tracks && data.tracks.length) {
              chunks.push(`<div class="Donemmynaija_search_group_label">SONGS</div>`);
              data.tracks.forEach((t) => {
                chunks.push(
                  `<div class="Donemmynaija_search_row Donemmynaija_play_trigger"
                    data-track-id="${escapeHtml(t.id)}"
                    data-title="${escapeHtml(t.title)}"
                    data-artist="${escapeHtml(t.artist)}"
                    data-audio="${escapeHtml(t.audio_url)}"
                    data-cover="${escapeHtml(t.cover_url)}"
                  >
                    ${
                      t.cover_url
                        ? `<img class="Donemmynaija_search_thumb" src="${escapeHtml(t.cover_url)}" alt="" />`
                        : `<div class="Donemmynaija_search_thumb"></div>`
                    }
                    <div class="Donemmynaija_search_main">
                      <div class="Donemmynaija_card_title">${escapeHtml(t.title)}</div>
                      <div class="Donemmynaija_card_submeta">${escapeHtml(t.artist)}${
                    t.producer ? ` &middot; Prod. ${escapeHtml(t.producer)}` : ""
                  }</div>
                    </div>
                  </div>`
                );
              });
            }

            if (data.albums && data.albums.length) {
              chunks.push(`<div class="Donemmynaija_search_group_label">ALBUMS &amp; EPS</div>`);
              data.albums.forEach((al) => {
                chunks.push(
                  `<a class="Donemmynaija_search_row" href="${escapeHtml(al.url)}">
                    ${
                      al.cover_url
                        ? `<img class="Donemmynaija_search_thumb" src="${escapeHtml(al.cover_url)}" alt="" />`
                        : `<div class="Donemmynaija_search_thumb"></div>`
                    }
                    <div class="Donemmynaija_search_main">
                      <div class="Donemmynaija_card_title">${escapeHtml(al.title)}</div>
                      <div class="Donemmynaija_card_submeta">${escapeHtml(al.artist)}</div>
                    </div>
                  </a>`
                );
              });
            }

            if (!chunks.length) {
              chunks.push(`<div class="Donemmynaija_notif_empty">No matches for “${escapeHtml(q)}”.</div>`);
            }

            searchPopover.innerHTML = chunks.join("");
            searchPopover.classList.add("is-open");
          } catch (_) {}
        }, 220);
      });

      document.addEventListener("click", function (e) {
        if (searchWrap && !searchWrap.contains(e.target)) {
          closeSearchPopover();
        }
      });
    }

    // Live Follow / Unfollow toggle
    document.addEventListener("click", function (e) {
      const followBtn = e.target.closest("[data-follow-username]");
      if (!followBtn) return;
      e.preventDefault();
      e.stopPropagation();

      const username = followBtn.dataset.followUsername;
      if (!username || followBtn.disabled) return;
      followBtn.disabled = true;

      fetch(`/follow/${encodeURIComponent(username)}/`, {
        method: "POST",
        headers: {
          "X-CSRFToken": getCookie("csrftoken"),
          "X-Requested-With": "XMLHttpRequest",
        },
      })
        .then((res) => (res.ok ? res.json() : null))
        .then((data) => {
          if (!data || typeof data.following === "undefined") return;
          followBtn.classList.toggle("is-following", Boolean(data.following));
          followBtn.textContent = data.following ? "Following" : "+ Follow";

          const followersEl = document.getElementById(`Donemmynaija_followers_${username}`);
          if (followersEl && typeof data.followers !== "undefined") {
            followersEl.textContent = String(data.followers);
          }
        })
        .finally(() => {
          followBtn.disabled = false;
        });
    });

    // Inline like toggle
    document.addEventListener("click", function (e) {
      const likeBtn = e.target.closest("[data-like-track]");
      if (!likeBtn) return;
      e.stopPropagation();
      const trackId = likeBtn.dataset.likeTrack;
      if (!trackId) return;

      fetch(`/toggle-like/${encodeURIComponent(trackId)}/`, {
        method: "POST",
        headers: {
          "X-CSRFToken": getCookie("csrftoken"),
          "X-Requested-With": "XMLHttpRequest",
        },
      })
        .then((r) => (r.ok ? r.json() : null))
        .then((data) => {
          if (!data) return;
          likeBtn.classList.toggle("is-liked", Boolean(data.liked));
          const counter = document.getElementById(`Donemmynaija_likes_${trackId}`);
          if (counter && typeof data.likes !== "undefined") {
            counter.textContent = String(data.likes);
          }
        })
        .catch(() => {});
    });

    // Auth modal controls
    const authModal = document.getElementById("Donemmynaija_auth_modal");
    const authClose = document.getElementById("Donemmynaija_auth_close");
    const panelSignin = document.getElementById("Donemmynaija_panel_signin");
    const panelSignup = document.getElementById("Donemmynaija_panel_signup");
    const providerNote = document.getElementById("Donemmynaija_provider_note");
    const authTabs = document.querySelectorAll("[data-auth-tab]");

    function setAuthTab(tabName) {
      const isSignup = tabName === "signup";
      authTabs.forEach((btn) => {
        btn.classList.toggle("is-active", btn.dataset.authTab === tabName);
      });
      if (panelSignin) panelSignin.classList.toggle("is-hidden", isSignup);
      if (panelSignup) panelSignup.classList.toggle("is-hidden", !isSignup);
    }

    function openAuthModal(tabName) {
      if (!authModal) return;
      setAuthTab(tabName || "signin");
      authModal.style.display = "flex";
      authModal.setAttribute("aria-hidden", "false");
      closeDrawer();
    }

    function closeAuthModal() {
      if (!authModal) return;
      authModal.style.display = "none";
      authModal.setAttribute("aria-hidden", "true");
    }

    document.querySelectorAll("[data-auth-open]").forEach((btn) => {
      btn.addEventListener("click", function () {
        openAuthModal(btn.dataset.authOpen);
      });
    });

    authTabs.forEach((btn) => {
      btn.addEventListener("click", function () {
        setAuthTab(btn.dataset.authTab);
      });
    });

    document.querySelectorAll("[data-provider]").forEach((btn) => {
      btn.addEventListener("click", function () {
        if (providerNote) {
          providerNote.textContent = `${btn.dataset.provider} OAuth is not configured yet—use your username and password below.`;
        }
      });
    });

    if (authClose) authClose.addEventListener("click", closeAuthModal);
    if (authModal) {
      authModal.addEventListener("click", function (e) {
        if (e.target === authModal) closeAuthModal();
      });
      if (authModal.dataset.authRequired === "1") {
        openAuthModal("signin");
      }
    }

    // Audio playback, custom transport & play-count tracking
    const audioEl = document.getElementById("Donemmynaija_audio_el");
    const playerTitle = document.getElementById("Donemmynaija_player_title");
    const playerArtist = document.getElementById("Donemmynaija_player_artist");
    const playerCover = document.getElementById("Donemmynaija_player_cover");
    const stopBtn = document.getElementById("Donemmynaija_stop_btn");
    const togglePlayBtn = document.getElementById("Donemmynaija_toggle_play_btn");
    const scrubber = document.getElementById("Donemmynaija_scrubber");
    const currentTimeEl = document.getElementById("Donemmynaija_current_time");
    const durationTimeEl = document.getElementById("Donemmynaija_duration_time");
    const volumeSlider = document.getElementById("Donemmynaija_volume_slider");

    function formatTime(sec) {
      if (!Number.isFinite(sec) || sec < 0) return "0:00";
      const mins = Math.floor(sec / 60);
      const rem = Math.floor(sec % 60);
      return `${mins}:${rem < 10 ? "0" : ""}${rem}`;
    }

    if (audioEl && togglePlayBtn) {
      togglePlayBtn.addEventListener("click", function () {
        if (!audioEl.src) return;
        if (audioEl.paused) {
          audioEl.play().catch(() => {});
        } else {
          audioEl.pause();
        }
      });

      audioEl.addEventListener("play", function () {
        togglePlayBtn.innerHTML = "&#10074;&#10074;";
      });

      audioEl.addEventListener("pause", function () {
        togglePlayBtn.innerHTML = "&#9654;";
      });

      audioEl.addEventListener("loadedmetadata", function () {
        if (scrubber) scrubber.max = String(audioEl.duration || 100);
        if (durationTimeEl) durationTimeEl.textContent = formatTime(audioEl.duration);
      });

      audioEl.addEventListener("timeupdate", function () {
        if (scrubber && !scrubber.dataset.dragging) {
          scrubber.value = String(audioEl.currentTime || 0);
        }
        if (currentTimeEl) currentTimeEl.textContent = formatTime(audioEl.currentTime);
      });
    }

    if (audioEl && scrubber) {
      scrubber.addEventListener("pointerdown", () => {
        scrubber.dataset.dragging = "1";
      });
      scrubber.addEventListener("pointerup", () => {
        delete scrubber.dataset.dragging;
      });
      scrubber.addEventListener("input", function () {
        audioEl.currentTime = Number(scrubber.value || 0);
      });
    }

    if (audioEl && volumeSlider) {
      audioEl.volume = Number(volumeSlider.value || 0.9);
      volumeSlider.addEventListener("input", function () {
        audioEl.volume = Number(volumeSlider.value || 0.9);
      });
    }

    if (stopBtn && audioEl) {
      stopBtn.addEventListener("click", function () {
        audioEl.pause();
        audioEl.currentTime = 0;
      });
    }

    window.addEventListener("pagehide", function () {
      if (audioEl) {
        audioEl.pause();
      }
    });

    document.addEventListener("click", function (e) {
      const trigger = e.target.closest(".Donemmynaija_play_trigger");
      if (!trigger) return;

      closeSearchPopover();

      const trackId = trigger.dataset.trackId;
      const title = trigger.dataset.title || "Untitled Track";
      const artist = trigger.dataset.artist || "Donemmynaija Music";
      const audioUrl = trigger.dataset.audio || "";
      const coverUrl = trigger.dataset.cover || "";

      if (playerTitle) playerTitle.textContent = title;
      if (playerArtist) playerArtist.textContent = artist;
      if (playerCover) {
        if (coverUrl) {
          playerCover.src = coverUrl;
          playerCover.alt = title;
        } else {
          playerCover.removeAttribute("src");
        }
      }

      if (audioEl && audioUrl) {
        audioEl.src = audioUrl;
        audioEl.play().catch(() => {});
      }

      if (trackId) {
        const csrftoken = getCookie("csrftoken");
        fetch(`/api/play/${encodeURIComponent(trackId)}/`, {
          method: "POST",
          headers: {
            "X-CSRFToken": csrftoken,
            "X-Requested-With": "XMLHttpRequest",
          },
        })
          .then((res) => (res.ok ? res.json() : null))
          .then((data) => {
            if (!data || typeof data.Donemmynaija_plays === "undefined") return;
            const counter = document.getElementById(`Donemmynaija_plays_${trackId}`);
            if (counter) counter.textContent = `${data.Donemmynaija_plays} plays`;
          })
          .catch(() => {});
      }
    });

    // Keep footer player running across page navigation (PJAX)
    function shouldInterceptLink(link) {
      if (!link || !link.href) return false;
      if (link.target && link.target !== "_self") return false;
      if (link.hasAttribute("download") || link.dataset.noPjax !== undefined) return false;
      const url = new URL(link.href, window.location.origin);
      if (url.origin !== window.location.origin) return false;
      if (url.pathname.startsWith("/admin/")) return false;
      if (url.pathname.startsWith("/static/") || url.pathname.startsWith("/media/")) return false;
      return true;
    }

    async function navigatePjax(url, pushHistory) {
      try {
        const res = await fetch(url, {
          headers: { "X-Requested-With": "Donemmynaija-PJAX" },
        });
        if (!res.ok) {
          window.location.href = url;
          return;
        }
        const html = await res.text();
        const doc = new DOMParser().parseFromString(html, "text/html");
        const newMain = doc.querySelector("main.Donemmynaija_main");
        const currentMain = document.querySelector("main.Donemmynaija_main");
        if (!newMain || !currentMain) {
          window.location.href = url;
          return;
        }

        currentMain.innerHTML = newMain.innerHTML;
        document.title = doc.title;

        // Re-initialize studio upload/EP controls after PJAX navigation
        initUploadStudio();

        const targetUrl = new URL(url, window.location.origin);
        document.querySelectorAll(".Donemmynaija_nav_link").forEach((nav) => {
          if (!nav.href) return;
          const navUrl = new URL(nav.href, window.location.origin);
          nav.classList.toggle("is-active", navUrl.pathname === targetUrl.pathname);
        });

        closeDrawer();
        closeSearchPopover();

        const yearNow = currentMain.querySelector("#Donemmynaija_year");
        if (yearNow) {
          yearNow.textContent = String(Math.max(2027, new Date().getFullYear()));
        }

        if (pushHistory) {
          window.history.pushState({ Donemmynaija_pjax: true }, "", url);
        }
        window.scrollTo({ top: 0, behavior: "instant" });
      } catch (_) {
        window.location.href = url;
      }
    }

    document.addEventListener("click", function (e) {
      if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const link = e.target.closest("a[href]");
      if (!shouldInterceptLink(link)) return;
      e.preventDefault();
      navigatePjax(link.href, true);
    });

    window.addEventListener("popstate", function () {
      navigatePjax(window.location.href, false);
    });

    const yearEl = document.getElementById("Donemmynaija_year");
    if (yearEl) {
      const currentYear = new Date().getFullYear();
      yearEl.textContent = String(Math.max(2027, currentYear));
    }
  });
})();