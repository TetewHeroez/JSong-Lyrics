/* ========================================
   JSong Lyrics — Application Logic
   ======================================== */

(function () {
    'use strict';

    // ── State ──
    let albums = [];
    const songsById = new Map();
    const songCache = new Map();
    const albumBrowseState = new Map();
    let visibleAlbum = null;
    let currentSongId = null;
    let routeVersion = 0;
    let scrollTimeout;
    let showAllFurigana = false;
    let showTranslation = false;
    let jlptMode = 'off';
    let jlptData = null;
    let jlptLoading = false;

    // ── DOM References ──
    const $ = (sel) => document.querySelector(sel);
    const libraryView = $('#library-view');
    const libraryLink = $('#library-link');
    const libraryTitle = $('#library-title');
    const libraryCount = $('#library-count');
    const albumGrid = $('#album-grid');
    const albumShortcuts = $('#album-shortcuts');
    const albumView = $('#album-view');
    const albumHero = $('#album-hero');
    const albumCover = $('#album-cover');
    const albumTitle = $('#album-title');
    const albumCount = $('#album-count');
    const albumTracks = $('#album-tracks');
    const trackSearch = $('#track-search');
    const trackStatus = $('#track-status');
    const songView = $('#song-view');
    const topBar = $('#top-bar');
    const backLink = $('#back-link');
    const mobileBrand = $('#mobile-brand');
    const lyricsContainer = $('#lyrics-container');
    const songTitle = $('#song-title');
    const songArtist = $('#song-artist');
    const songOpening = $('#song-opening');
    const lyricsControls = $('#lyrics-controls');
    const toggleFuriganaBtn = $('#toggle-furigana');
    const toggleTranslationBtn = $('#toggle-translation');
    const jlptButton = $('#jlpt-button');
    const jlptMenu = $('#jlpt-menu');
    const jlptChoices = jlptMenu.querySelectorAll('[data-jlpt-choice]');
    const jlptLegend = $('#jlpt-legend');
    const jlptStatus = $('#jlpt-status');
    const sidebar = $('#sidebar');
    const sidebarOverlay = $('#sidebar-overlay');
    const menuBtn = $('#menu-btn');
    const sidebarClose = $('#sidebar-close');
    const mobileLayout = window.matchMedia('(max-width: 768px)');
    const fontSlider = $('#font-size-slider');
    const spotifyEmbedContainer = $('#spotify-embed-container');
    const spotifyIframe = $('#spotify-iframe');
    const youtubeIframe = $('#youtube-iframe');
    const playerLink = $('#player-link');
    const songStatsContainer = $('#song-stats-container');
    const songStatsList = $('#song-stats-list');

    // ── Initialization ──
    async function init() {
        bindEvents();
        try {
            const [albumList, songs] = await Promise.all([
                fetchJson('data/albums.json'),
                fetchJson('index.json')
            ]);
            albums = albumList.map(album => ({ ...album, songs: [] }));
            const other = albums.find(album => album.id === 'other') ?? albums[0];
            for (const song of songs) {
                const albumId = song.albumId ?? (song.artist === 'AliA' ? 'alia' : 'other');
                const album = albums.find(item => item.id === albumId) ?? other;
                const songMeta = { ...song, albumId: album.id };
                album.songs.push(songMeta);
                songsById.set(song.id, songMeta);
            }

            renderLibrary();
            history.scrollRestoration = 'manual';
            const savedSongId = localStorage.getItem('jsong_current_song');
            if (!location.hash && songsById.has(savedSongId)) {
                history.replaceState(null, '', `#song/${encodeURIComponent(savedSongId)}`);
            }
            renderRoute();
            window.addEventListener('hashchange', () => renderRoute(true));
        } catch (e) {
            console.error('Failed to load the library:', e);
            libraryCount.textContent = 'Koleksi gagal dimuat. Coba muat ulang halaman.';
        }
    }

    // ── Album Library ──
    function renderLibrary() {
        libraryCount.textContent = `${albums.length} album · ${songsById.size} lagu`;
        albumGrid.innerHTML = albums.map(album => `
            <li>
                <a class="album-card" href="#album/${encodeURIComponent(album.id)}" data-album="${escapeHtml(album.id)}">
                    ${coverMarkup(album)}
                    <div class="album-card-info">
                        <span class="album-card-title">${escapeHtml(album.title)}</span>
                        <span class="album-card-count">${album.songs.length} lagu</span>
                    </div>
                </a>
            </li>
        `).join('');

        albumShortcuts.innerHTML = albums.map(album => `
            <li>
                <a class="album-shortcut" href="#album/${encodeURIComponent(album.id)}" data-album="${escapeHtml(album.id)}">
                    ${coverMarkup(album)}
                    <span>${escapeHtml(album.title)}</span>
                </a>
            </li>
        `).join('');
    }

    function coverMarkup(album) {
        const tiles = Array.isArray(album.cover) ? album.cover : [album.cover];
        return `<span class="album-art ${tiles.length > 1 ? 'album-art-mosaic' : ''}" aria-hidden="true">
            ${tiles.map(src => `<img src="${escapeHtml(src)}" width="300" height="300" alt="" decoding="async">`).join('')}
        </span>`;
    }

    function renderAlbum(album) {
        const saved = albumBrowseState.get(album.id);
        visibleAlbum = album;
        albumHero.dataset.album = album.id;
        albumCover.innerHTML = coverMarkup(album);
        albumTitle.textContent = album.title;
        albumCount.textContent = `${album.songs.length} lagu`;
        trackSearch.value = saved?.query ?? '';
        renderTrackList();
        window.scrollTo({ top: saved?.scroll ?? 0, behavior: 'instant' });
    }

    function renderTrackList() {
        const query = trackSearch.value.normalize('NFKC').toLowerCase().trim();
        const terms = query ? query.split(/\s+/) : [];
        const groups = new Map();

        for (const [index, song] of visibleAlbum.songs.entries()) {
            const series = song.series ?? '';
            const opening = song.opening ? `OP ${song.opening}` : '';
            const searchText = [song.title, song.titleJa, song.artist, series, opening, song.stats?.album]
                .join(' ').normalize('NFKC').toLowerCase();
            if (!terms.every(term => searchText.includes(term))) continue;

            if (!groups.has(series)) groups.set(series, []);
            groups.get(series).push(`
                <li>
                    <a class="track-row" href="#song/${encodeURIComponent(song.id)}">
                        <span class="track-number">${String(song.opening ?? index + 1).padStart(2, '0')}</span>
                        <span class="track-info">
                            <span class="track-title">${escapeHtml(song.title)}</span>
                            <span class="track-artist">${escapeHtml(song.artist)}</span>
                        </span>
                        <span class="track-duration">${formatDuration(song.stats?.durationMs)}</span>
                        <span class="track-arrow" aria-hidden="true"></span>
                    </a>
                </li>
            `);
        }

        albumTracks.innerHTML = Array.from(groups, ([series, rows]) => `
            ${series ? `<h3 class="track-group-title">${escapeHtml(series)}</h3>` : ''}
            <ul class="track-list">${rows.join('')}</ul>
        `).join('');
        trackStatus.hidden = groups.size > 0;
        trackStatus.textContent = query ? 'Tidak ada lagu yang cocok.' : 'Album ini belum berisi lagu.';
    }

    function renderRoute(moveFocus = false) {
        saveSongScroll();
        currentSongId = null;
        const version = ++routeVersion;
        if (visibleAlbum) {
            albumBrowseState.set(visibleAlbum.id, { query: trackSearch.value, scroll: window.scrollY });
            visibleAlbum = null;
        }

        const [page, id] = location.hash.slice(1).split('/');
        const song = page === 'song' ? songsById.get(id) : null;
        const albumId = song?.albumId ?? (page === 'album' ? id : null);
        const album = albums.find(item => item.id === albumId);
        const view = song ? 'song' : album ? 'album' : 'library';
        topBar.dataset.view = view;
        libraryView.hidden = view !== 'library';
        albumView.hidden = view !== 'album';
        songView.hidden = view !== 'song';
        mobileBrand.hidden = view !== 'library';
        backLink.hidden = view === 'library';
        backLink.textContent = song ? album.title : 'Koleksi album';
        backLink.href = song ? `#album/${encodeURIComponent(album.id)}` : '#albums';
        lyricsControls.hidden = true;
        jlptStatus.textContent = '';
        setJlptMenuOpen(false);
        updateJlptDisplay();

        if (view === 'library') {
            libraryLink.setAttribute('aria-current', 'page');
        } else {
            libraryLink.removeAttribute('aria-current');
        }
        for (const link of albumShortcuts.querySelectorAll('a')) {
            if (link.dataset.album === albumId) {
                link.setAttribute('aria-current', song ? 'location' : 'page');
            } else {
                link.removeAttribute('aria-current');
            }
        }
        closeSidebar();

        if (album && !song) {
            renderPlayer();
            renderAlbum(album);
        } else {
            window.scrollTo({ top: 0, behavior: 'instant' });
            if (song) {
                loadSong(song, version);
            } else {
                renderPlayer();
            }
        }

        if (moveFocus) {
            const heading = song ? songTitle : album ? albumTitle : libraryTitle;
            heading.focus({ preventScroll: true });
        }
    }

    // ── Song Reader ──
    async function loadSong(songMeta, version) {
        const songId = songMeta.id;
        localStorage.setItem('jsong_current_song', songId);
        songTitle.textContent = songMeta.title;
        songArtist.textContent = songMeta.artist;
        songOpening.hidden = !songMeta.opening;
        songOpening.textContent = songMeta.opening ? `${songMeta.series} · OP ${songMeta.opening}` : '';
        renderPlayer(songMeta);

        if (!songMeta.file) {
            const lyricsLink = songMeta.lyricsUrl?.startsWith('https://')
                ? `<a class="lyrics-link" href="${escapeHtml(songMeta.lyricsUrl)}" target="_blank" rel="noopener noreferrer">Baca lirik ↗</a>`
                : '';
            lyricsContainer.innerHTML = `
                <div class="song-notice">
                    <h2>Lirik</h2>
                    <p>Lirik belum tersedia di JSong.</p>
                    ${lyricsLink}
                </div>
            `;
            return;
        }

        let song = songCache.get(songId);
        if (!song) {
            lyricsContainer.innerHTML = '<p class="song-notice" role="status">Memuat lirik…</p>';
            try {
                song = await fetchJson(songMeta.file);
                songCache.set(songId, song);
            } catch (error) {
                console.error('Failed to load lyrics:', error);
                if (version === routeVersion) {
                    lyricsContainer.innerHTML = '<p class="song-notice" role="alert">Lirik gagal dimuat. Coba muat ulang halaman.</p>';
                }
                return;
            }
        }
        if (version !== routeVersion) return;

        songTitle.textContent = song.title;
        songArtist.textContent = song.artist;
        renderLyrics(song, songId);
        currentSongId = songId;
        lyricsControls.hidden = false;
        if (jlptLoading && jlptMode !== 'off') jlptStatus.textContent = 'Memuat data JLPT…';
        updateJlptDisplay();
        const savedScroll = Number(localStorage.getItem(`jsong_scroll_${songId}`)) || 0;
        window.scrollTo({ top: savedScroll, behavior: 'instant' });
    }

    function renderPlayer(song) {
        const spotifyId = song?.spotifyId;
        const youtubeId = spotifyId ? null : song?.youtubeId;
        spotifyIframe.hidden = !spotifyId;
        youtubeIframe.hidden = !youtubeId;
        if (spotifyId) {
            const id = encodeURIComponent(spotifyId);
            spotifyIframe.src = `https://open.spotify.com/embed/track/${id}`;
            playerLink.href = `https://open.spotify.com/track/${id}`;
            playerLink.textContent = 'Buka di Spotify ↗';
        } else {
            spotifyIframe.removeAttribute('src');
        }
        if (youtubeId) {
            const id = encodeURIComponent(youtubeId);
            youtubeIframe.src = `https://www.youtube.com/embed/${id}`;
            playerLink.href = `https://www.youtube.com/watch?v=${id}`;
            playerLink.textContent = 'Buka di YouTube ↗';
        } else {
            youtubeIframe.removeAttribute('src');
        }
        playerLink.hidden = !spotifyId && !youtubeId;

        const stats = song?.stats;
        const statRows = [
            ['Album', stats?.album],
            ['Rilis', stats?.releaseDate],
            ['Durasi', formatDuration(stats?.durationMs)]
        ].filter(([, value]) => value);
        songStatsContainer.hidden = statRows.length === 0;
        songStatsList.innerHTML = statRows.map(([label, value]) => `
            <div class="stat-row">
                <dt class="stat-label">${label}</dt>
                <dd class="stat-val">${escapeHtml(value)}</dd>
            </div>
        `).join('');
        spotifyEmbedContainer.hidden = playerLink.hidden && songStatsContainer.hidden;
        songView.classList.toggle('with-player', !spotifyEmbedContainer.hidden);
    }

    function renderLyrics(song, songId) {
        const linesHtml = song.lines.map((line, li) => {
            if (line.empty) {
                return '<div class="lyrics-line lyrics-empty"></div>';
            }

            const segHtml = line.segments.map((seg, si) => {
                if (seg.ruby) {
                    // Kanji with furigana — clickable
                    return `<span class="word" data-l="${li}" data-s="${si}" tabindex="0">`
                        + `<span class="reading">${escapeHtml(seg.ruby)}</span>`
                        + `<span class="base">${escapeHtml(seg.text)}</span>`
                        + `</span>`;
                }
                // Plain text (hiragana, katakana, punctuation)
                return `<span class="text">${escapeHtml(seg.text)}</span>`;
            }).join('');

            const transHtml = line.translation
                ? `<div class="translation"><span>${escapeHtml(line.translation)}</span></div>`
                : '';

            return `<div class="lyrics-line">`
                + `<div class="japanese-line" lang="ja">${segHtml}</div>`
                + transHtml
                + `</div>`;
        }).join('');

        // Wrap in lyrics-wrapper for max-width centering
        lyricsContainer.innerHTML = `<div class="lyrics-wrapper">${linesHtml}</div>`;
        if (jlptData) annotateJlptLyrics(songId);

        // Re-apply global toggle classes
        lyricsContainer.classList.toggle('show-all-furigana', showAllFurigana);
        lyricsContainer.classList.toggle('show-translation', showTranslation);
    }

    // ── JLPT ──
    function setJlptMenuOpen(open) {
        jlptMenu.hidden = !open;
        jlptButton.setAttribute('aria-expanded', String(open));
        if (open) {
            const selected = jlptMenu.querySelector('[aria-pressed="true"]');
            (selected ?? jlptChoices[0]).focus();
        }
    }

    function updateJlptDisplay() {
        const active = !lyricsControls.hidden && jlptMode !== 'off' && Boolean(jlptData);
        lyricsContainer.dataset.jlptMode = active ? jlptMode : 'off';
        jlptLegend.hidden = !active;
        jlptButton.classList.toggle('active', active);
        for (const choice of jlptChoices) {
            choice.setAttribute('aria-pressed', String(choice.dataset.jlptChoice === jlptMode));
        }
    }

    async function loadJlptData() {
        jlptLoading = true;
        try {
            const data = await fetchJson('data/jlpt.json');
            if (!data?.kanji || !data?.words) throw new Error('Format data JLPT tidak valid');

            jlptData = data;
            if (currentSongId) annotateJlptLyrics(currentSongId);
            jlptStatus.textContent = '';
        } catch (error) {
            console.error('Failed to load JLPT data:', error);
            jlptData = null;
            if (jlptMode !== 'off') {
                jlptMode = 'off';
                if (currentSongId) {
                    jlptStatus.textContent = 'Data JLPT gagal dimuat. Pilih kembali mode JLPT untuk mencoba lagi.';
                }
            }
        } finally {
            jlptLoading = false;
            updateJlptDisplay();
        }
    }

    function levelsByPosition(text, ranges = []) {
        const levels = new Array(text.length);
        for (const [start, end, level, surface] of ranges) {
            if (text.slice(start, end) === surface) levels.fill(level, start, end);
        }
        return levels;
    }

    function annotateJlptLyrics(songId) {
        const songWords = jlptData.words[songId];
        const songGrammar = jlptData.grammar?.[songId];
        lyricsContainer.querySelectorAll('.lyrics-line').forEach((line, lineIndex) => {
            const segments = [...line.querySelectorAll('.japanese-line .base, .japanese-line .text')];
            if (segments.length === 0) return;

            // Ranges refer to the full line and can span multiple furigana segments.
            const lineText = segments.map(segment => segment.textContent).join('');
            const wordLevels = levelsByPosition(lineText, songWords?.[lineIndex]);
            const grammarLevels = levelsByPosition(lineText, songGrammar?.[lineIndex]);

            let offset = 0;
            for (const segment of segments) {
                const pieces = [];
                for (const character of segment.textContent) {
                    const kanji = jlptData.kanji[character];
                    const word = wordLevels[offset];
                    const grammar = grammarLevels[offset];
                    offset += character.length;

                    const last = pieces.at(-1);
                    if (last && last.kanji === kanji && last.word === word && last.grammar === grammar) {
                        last.text += character;
                    } else {
                        pieces.push({ text: character, kanji, word, grammar });
                    }
                }

                if (!pieces.some(piece => piece.kanji || piece.word || piece.grammar)) continue;
                segment.replaceChildren(...pieces.map(({ text, kanji, word, grammar }) => {
                    if (!kanji && !word && !grammar) return text;
                    const span = document.createElement('span');
                    span.textContent = text;
                    if (kanji) span.dataset.jlptKanji = kanji;
                    if (word) span.dataset.jlptWord = word;
                    if (grammar) span.dataset.jlptGrammar = grammar;
                    return span;
                }));
            }
        });
    }

    // ── Event Binding ──
    function bindEvents() {
        // Toggle all furigana
        toggleFuriganaBtn.addEventListener('click', () => {
            showAllFurigana = !showAllFurigana;
            lyricsContainer.classList.toggle('show-all-furigana', showAllFurigana);
            toggleFuriganaBtn.classList.toggle('active', showAllFurigana);
            toggleFuriganaBtn.setAttribute('aria-pressed', String(showAllFurigana));
        });

        // Font size slider
        fontSlider.addEventListener('input', (e) => {
            document.documentElement.style.setProperty('--font-scale', e.target.value);
        });

        // Toggle translation
        toggleTranslationBtn.addEventListener('click', () => {
            showTranslation = !showTranslation;
            lyricsContainer.classList.toggle('show-translation', showTranslation);
            toggleTranslationBtn.classList.toggle('active', showTranslation);
            toggleTranslationBtn.setAttribute('aria-pressed', String(showTranslation));
        });

        jlptButton.addEventListener('click', () => setJlptMenuOpen(jlptMenu.hidden));
        for (const choice of jlptChoices) {
            choice.addEventListener('click', () => {
                const mode = choice.dataset.jlptChoice;
                jlptMode = jlptMode === mode ? 'off' : mode;
                const needsData = jlptMode !== 'off' && !jlptData;
                jlptStatus.textContent = needsData ? 'Memuat data JLPT…' : '';
                updateJlptDisplay();
                if (needsData && !jlptLoading) loadJlptData();
            });
        }

        function closeJlptMenuOutside(event) {
            if (!jlptMenu.hidden && !jlptButton.contains(event.target) && !jlptMenu.contains(event.target)) {
                setJlptMenuOpen(false);
            }
        }
        document.addEventListener('click', closeJlptMenuOutside);
        document.addEventListener('focusin', closeJlptMenuOutside);

        // Per-word furigana toggle (event delegation)
        lyricsContainer.addEventListener('click', (e) => {
            const word = e.target.closest('.word');
            if (word) {
                word.classList.toggle('show-word-furigana');
            }
        });

        // Keyboard support for word toggle
        lyricsContainer.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' || e.key === ' ') {
                const word = e.target.closest('.word');
                if (word) {
                    e.preventDefault();
                    word.classList.toggle('show-word-furigana');
                }
            }
        });

        window.addEventListener('scroll', () => {
            if (!currentSongId) return;
            clearTimeout(scrollTimeout);
            scrollTimeout = setTimeout(saveSongScroll, 100);
        }, { passive: true });
        window.addEventListener('pagehide', saveSongScroll);
        trackSearch.addEventListener('input', renderTrackList);

        // Sidebar
        closeSidebar();
        mobileLayout.addEventListener('change', () => closeSidebar());
        menuBtn.addEventListener('click', openSidebar);
        sidebarClose.addEventListener('click', () => closeSidebar(true));
        sidebarOverlay.addEventListener('click', () => closeSidebar(true));
        sidebar.addEventListener('click', (event) => {
            const link = event.target.closest('a');
            if (link?.hash === location.hash) closeSidebar(true);
        });

        // Keyboard shortcut: Escape to close sidebar
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                if (!jlptMenu.hidden) {
                    setJlptMenuOpen(false);
                    jlptButton.focus();
                    return;
                }
                closeSidebar(true);
            }
        });
    }

    // ── Sidebar Helpers ──
    function openSidebar() {
        sidebar.inert = false;
        sidebar.classList.add('open');
        sidebarOverlay.classList.add('open');
        menuBtn.setAttribute('aria-expanded', 'true');
        sidebarClose.focus();
    }

    function closeSidebar(restoreFocus = false) {
        const wasOpen = sidebar.classList.contains('open');
        sidebar.classList.remove('open');
        sidebarOverlay.classList.remove('open');
        sidebar.inert = mobileLayout.matches;
        menuBtn.setAttribute('aria-expanded', 'false');
        if (restoreFocus && wasOpen) menuBtn.focus();
    }

    // ── Utilities ──
    async function fetchJson(file) {
        const response = await fetch(file);
        if (!response.ok) throw new Error(`Gagal memuat ${file}`);
        return response.json();
    }

    function saveSongScroll() {
        clearTimeout(scrollTimeout);
        if (currentSongId) localStorage.setItem(`jsong_scroll_${currentSongId}`, window.scrollY);
    }

    function formatDuration(durationMs) {
        if (!Number.isFinite(durationMs)) return '';
        const minutes = Math.floor(durationMs / 60000);
        const seconds = Math.floor((durationMs % 60000) / 1000);
        return `${minutes}:${String(seconds).padStart(2, '0')}`;
    }

    function escapeHtml(str) {
        const entities = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
        return String(str).replace(/[&<>"']/g, character => entities[character]);
    }

    // ── Start ──
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }

})();
