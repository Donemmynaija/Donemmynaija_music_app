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

  document.addEventListener("DOMContentLoaded", function () {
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

    // Upload studio step switcher & EP track builder
    const uploadTypeInput = document.getElementById("Donemmynaija_upload_type_input");
    const typeLabel = document.getElementById("Donemmynaija_selected_type_label");
    const albumFields = document.getElementById("Donemmynaija_album_fields");
    const singleFields = document.getElementById("Donemmynaija_single_fields");
    const featBlock = document.getElementById("Donemmynaija_feat_block");
    let selectedUploadType = "song";

    const typeTitles = {
      song: "Uploading: Song",
      album: "Uploading: Album / EP",
      non_musical: "Uploading: Non-Musical",
    };

    function syncUploadFields(type) {
      selectedUploadType = type;
      if (uploadTypeInput) uploadTypeInput.value = type;
      if (typeLabel) typeLabel.textContent = typeTitles[type] || "Uploading: Song";
      if (albumFields) albumFields.classList.toggle("is-hidden", type !== "album");
      if (singleFields) singleFields.classList.toggle("is-hidden", type === "album");
      if (featBlock) featBlock.classList.toggle("is-hidden", type === "album");
    }

    function bindPageFeatures(root) {
      const scope = root || document;

      scope.querySelectorAll(".Donemmynaija_type_card").forEach((card) => {
        if (card.dataset.dmBound === "1") return;
        card.dataset.dmBound = "1";
        card.addEventListener("click", function () {
          document.querySelectorAll(".Donemmynaija_type_card").forEach((c) => {
            c.classList.remove("is-selected");
            const check = c.querySelector(".Donemmynaija_type_check");
            if (check) check.innerHTML = "";
          });
          card.classList.add("is-selected");
          const check = card.querySelector(".Donemmynaija_type_check");
          if (check) check.innerHTML = "&#10003;";
          syncUploadFields(card.dataset.uploadType || "song");
        });
      });

      const localNextBtn = scope.querySelector("#Donemmynaija_next_step_btn");
      const localStep1 = document.getElementById("Donemmynaija_step1_actions");
      const localForm = document.getElementById("Donemmynaija_upload_form");
      if (localNextBtn && localStep1 && localForm && localNextBtn.dataset.dmBound !== "1") {
        localNextBtn.dataset.dmBound = "1";
        localNextBtn.addEventListener("click", function () {
          syncUploadFields(selectedUploadType);
          localStep1.classList.add("is-hidden");
          localForm.classList.remove("is-hidden");
        });
      }

      const localBackBtn = scope.querySelector("#Donemmynaija_back_step_btn");
      if (localBackBtn && localStep1 && localForm && localBackBtn.dataset.dmBound !== "1") {
        localBackBtn.dataset.dmBound = "1";
        localBackBtn.addEventListener("click", function () {
          localForm.classList.add("is-hidden");
          localStep1.classList.remove("is-hidden");
        });
      }

      const localAddBtn = scope.querySelector("#Donemmynaija_add_track_btn");
      const localEpList = document.getElementById("Donemmynaija_ep_tracks_list");
      if (localAddBtn && localEpList && localAddBtn.dataset.dmBound !== "1") {
        localAddBtn.dataset.dmBound = "1";
        localAddBtn.addEventListener("click", function () {
          const index = localEpList.querySelectorAll(".Donemmynaija_ep_track_card").length + 1;
          const card = document.createElement("div");
          card.className = "Donemmynaija_ep_track_card";
          card.innerHTML = `
            <div class="Donemmynaija_ep_track_label">Track ${index}</div>
            <div class="Donemmynaija_field">
              <label>Track Title</label>
              <input type="text" name="ep_track_title" placeholder="Track ${index} title" />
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
          localEpList.appendChild(card);
        });
      }

      const localFeatInput = scope.querySelector("#Donemmynaija_featured_input");
      const localFeatPreview = scope.querySelector("#Donemmynaija_feat_preview");
      if (localFeatInput && localFeatPreview && localFeatInput.dataset.dmBound !== "1") {
        localFeatInput.dataset.dmBound = "1";
        const updateFeatPreview = () => {
          const raw = (localFeatInput.value || "").trim();
          localFeatPreview.textContent = raw ? `Preview: feat. ${raw}` : "Preview: —";
        };
        localFeatInput.addEventListener("input", updateFeatPreview);
        updateFeatPreview();
      }
    }

    bindPageFeatures(document);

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

        const targetUrl = new URL(url, window.location.origin);
        document.querySelectorAll(".Donemmynaija_nav_link").forEach((nav) => {
          if (!nav.href) return;
          const navUrl = new URL(nav.href, window.location.origin);
          nav.classList.toggle("is-active", navUrl.pathname === targetUrl.pathname);
        });

        closeDrawer();
        bindPageFeatures(currentMain);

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

    // Footer auto-updating year starting from 2015
    const yearEl = document.getElementById("Donemmynaija_year");
    if (yearEl) {
      const currentYear = new Date().getFullYear();
      yearEl.textContent = String(Math.max(2027, currentYear));
    }
  });
})();