/**
 * @typedef {Object} Lyric
 * @property {number} time
 * @property {string} text
 * @property {string} raw_time
 * @property {boolean} special
 */
/**
 * @typedef {Object} Settings
 * @property {string} country - Unique session identifier
 * @property {number} song_length - Nested user details
 * @property {string} read_direction - The user's full name
 * @property {string} filename - Optional age property
 * @property {Object} BPM - Unique session identifier
 * @property {string} artist - Nested user details
 * @property {string} title - Nested user details
 */

/**
 * @typedef {Object} Song
 * @property {Settings} settings
 * @property {Lyric[]} lyrics
 */

/** @type {Song} */
var song = {};

function clearLyrics() {
  let elem_lyrics = document.getElementById("lyrics-container");
  elem_lyrics.replaceChildren();
  song = {};
}

async function loadLyrics(countryCode) {
  const response = await fetch(`/static/data/lyrics/${countryCode}.json`)
  song = await response.json()
}

/**
 * Processes a new user registration.
 * @param {Lyric} line - The new user's data.
 * @param {number} i - The chosen username.
 * @returns {Object} html lyric line
 */
function build_lyric_line(line, i) {
  let elem_line = document.createElement("p");
  elem_line.classList.add("font-headline");
  elem_line.classList.add("text-2xl");
  elem_line.classList.add("font-bold");
  elem_line.classList.add("text-lyrics-unimportant");
  elem_line.classList.add("leading-tight");
  elem_line.id = `lyric-line-${i}`;
  elem_line.textContent = line.text;

  return elem_line
}

function build_instrumental_line(i) {
  let elem_line = document.createElement("div");
  elem_part = document.createElement("div");
  elem_part.classList.add("h-0point5");
  elem_line.append(elem_part)
  elem_line.append(build_lyric_line({text:'♪'}, i))
  elem_line.append(elem_part.cloneNode(true))

  return elem_line
}

function build_noop_line(i, height = 0) {
  let elem_line = document.createElement("div");
  elem_line.classList.add("text-lyrics-unimportant");
  elem_line.style = `height:${height}rem`;
  elem_line.id = `lyric-line-${i}`;

  return elem_line
}

function buildLyrics() {
  console.log("building song");

  document.getElementById("song-title").textContent = song.settings.title
  document.getElementById("song-artist").textContent = song.settings.artist
  document.getElementById("song-title-small").textContent = song.settings.title
  document.getElementById("song-artist-small").textContent = song.settings.artist
  document.getElementById("album-art").src = `static/data/album_art/${song.settings.country}.jpg`
  document.getElementById("location-text").innerText = song.settings.country
  document.getElementById("location-text-small").innerText = song.settings.country

  if (song.lyrics.length > 0) {
    for (let visible of document.getElementsByClassName('visible-with-lyrics')) {
      visible.classList.add('visible-with-lyrics-on')
      visible.classList.remove('visible-with-lyrics-off')
    }
    for (let visible of document.getElementsByClassName('invisible-with-lyrics')) {
      visible.classList.add('invisible-with-lyrics-on')
      visible.classList.remove('invisible-with-lyrics-off')
    }
  } else {
    for (let visible of document.getElementsByClassName('visible-with-lyrics')) {
      visible.classList.add('visible-with-lyrics-off')
      visible.classList.remove('visible-with-lyrics-on')
    }
    for (let visible of document.getElementsByClassName('invisible-with-lyrics')) {
      visible.classList.add('invisible-with-lyrics-off')
      visible.classList.remove('invisible-with-lyrics-on')
    }
  }

  let elem_lyrics = document.getElementById("lyrics-container");
  for (let i in song.lyrics) {
    let line = song.lyrics[i]

    let elem_line;

    if (line.text == 'INSTRUMENTAL' && line.special) {
      elem_line = build_instrumental_line(i)
    } else if (line.text == 'BREAK' && line.special) {
      elem_line = build_noop_line(i, 1)
    } else if (line.special) {
      elem_line = build_noop_line(i)
    } else {
      elem_line = build_lyric_line(line, i)
    }
    elem_lyrics.append(elem_line);
  }

  document.getElementById("lyric-line-0").scrollIntoView({
    behavior: "smooth",
    block: "start",
    // inline: 'start',
  });
}

function unhighlightLines() {
  for (let i = 0; i < song.lyrics.length; i++) {
    let curr_line = document.getElementById(`lyric-line-${i}`)
    curr_line.classList.remove("text-lyrics-important");
    curr_line.classList.remove("text-lyrics-queue");
    curr_line.classList.add("text-lyrics-unimportant");
  }
}

function highlightLine(i) {
  unhighlightLines()
  let curr_line = document.getElementById(`lyric-line-${i}`);
  let next_line = document.getElementById(`lyric-line-${i+1}`);

  if (curr_line) {
    curr_line.classList.remove("text-lyrics-unimportant");
    curr_line.classList.remove("text-lyrics-queue");
    curr_line.classList.add("text-lyrics-important");
  }
  if (next_line && song.lyrics[i].special && song.lyrics[i].text != 'INSTRUMENTAL') {
    next_line.classList.remove("text-lyrics-important");
    next_line.classList.remove("text-lyrics-unimportant");
    next_line.classList.add("text-lyrics-queue");
  }

  if (song.settings.read_direction == "lt") {
    curr_line.scrollIntoView({
      behavior: "smooth",
      block: "start",
      // inline: 'start',
    });
  } else if (song.settings.read_direction == "tr") {
    curr_line.scrollIntoView({
      behavior: "smooth",
      // block: "start",
      inline: 'start',
    });
  }
}

function playLyrics() {
  const audio = document.getElementById('song-audio-player');
  audio.src = `static/data/audio/${song.settings.filename}`
  console.log(audio.id)
  console.log(audio.src)
  const progressBar = document.getElementById('progress-bar');

  // Update progress bar as song plays
  audio.addEventListener('timeupdate', () => {
      const { currentTime, duration } = audio;
      const progressPercent = (currentTime / duration) * 100;
      progressBar.style.width = `${progressPercent}%`;
  });

  audio.play()

  if (!audio.paused)
    for (let i = 0; i < song.lyrics.length; i++)
      if (song.lyrics[i].time !== null)
        setTimeout(highlightLine, song.lyrics[i].time*1000, i);
}

async function loadAndPlay(countryCode) {
  clearLyrics()
  await loadLyrics(countryCode)
  buildLyrics()
  playLyrics()
}

loadAndPlay('greece')

// const intervalId = setInterval(() => {
//   next_line();
// }, 1000);
