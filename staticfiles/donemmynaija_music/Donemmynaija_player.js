(function () {
  function getCookie(name) {
    const value = `; ${document.cookie}`;
    const parts = value.split(`; ${name}=`);
    if (parts.length === 2) return decodeURIComponent(parts.pop().split(";").shift());
    return "";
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
    const step1 = document.getElementById("Donemmynaija_step1_actions");
    const uploadForm = document.getElementById("Donemmynaija_upload_form");
    const uploadTypeInput = document.getElementById("Donemmynaija_upload_type_input");
    const typeLabel = document.getElementById("Donemmynaija_selected_type_label");
    const albumFields = document.getElementById("Donemmynaija_album_fields");
    const singleFields = document.getElementById("Donemmynaija_single_fields");
    const featBlock = document.getElementById("Donemmynaija_feat_block");
    const nextStepBtn = document.getElementById("Donemmynaija_next_step_btn");
    const backStepBtn = document.getElementById("Donemmynaija_back_step_btn");
    const addTrackBtn = document.getElementById("Donemmynaija_add_track_btn");
    const epTracksList = document.getElementById("Donemmynaija_ep_tracks_list");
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

    document.querySelectorAll(".Donemmynaija_type_card").forEach((card) => {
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

    if (nextStepBtn && step1 && uploadForm) {
      nextStepBtn.addEventListener("click", function () {
        syncUploadFields(selectedUploadType);
        step1.classList.add("is-hidden");
        uploadForm.classList.remove("is-hidden");
      });
    }

    if (backStepBtn && step1 && uploadForm) {
      backStepBtn.addEventListener("click", function () {
        uploadForm.classList.add("is-hidden");
        step1.classList.remove("is-hidden");
      });
    }

    if (addTrackBtn && epTracksList) {
      addTrackBtn.addEventListener("click", function () {
        const index = epTracksList.querySelectorAll(".Donemmynaija_ep_track_card").length + 1;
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
        epTracksList.appendChild(card);
      });
    }

    // Featured artist live preview
    const featInput = document.getElementById("Donemmynaija_featured_input");
    const featPreview = document.getElementById("Donemmynaija_feat_preview");
    if (featInput && featPreview) {
      const updateFeatPreview = () => {
        const raw = (featInput.value || "").trim();
        featPreview.textContent = raw ? `Preview: feat. ${raw}` : "Preview: —";
      };
      featInput.addEventListener("input", updateFeatPreview);
      updateFeatPreview();
    }

    // Audio playback & play-count tracking
    const audioEl = document.getElementById("Donemmynaija_audio_el");
    const playerTitle = document.getElementById("Donemmynaija_player_title");
    const playerArtist = document.getElementById("Donemmynaija_player_artist");
    const playerCover = document.getElementById("Donemmynaija_player_cover");

    document.querySelectorAll(".Donemmynaija_play_trigger").forEach((el) => {
      el.addEventListener("click", function () {
        const trackId = el.dataset.trackId;
        const title = el.dataset.title || "Untitled Track";
        const artist = el.dataset.artist || "Donemmynaija Music";
        const audioUrl = el.dataset.audio || "";
        const coverUrl = el.dataset.cover || "";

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
          fetch(`/api/play/${trackId}/`, {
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
    });

    // Footer auto-updating year starting from 2015
    const yearEl = document.getElementById("Donemmynaija_year");
    if (yearEl) {
      const currentYear = new Date().getFullYear();
      yearEl.textContent = String(Math.max(2027, currentYear));
    }
  });
})();