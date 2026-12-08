/*
 * Halaman profil tim (publik, tanpa login).
 *
 * Data anggota ada di array MEMBERS. Field opsional (role, bio, github, linkedin,
 * email, photo) hanya ditampilkan bila diisi, jadi cukup edit di sini untuk melengkapi.
 *   photo: path gambar, misal "assets/img/kemal.jpg" (bila kosong dipakai inisial nama)
 */
const MEMBERS = [
  {
    name: "Pangeran Clevario Decaesario",
    nim: "103012400148",
    color: "#2563eb",
    role: "",
    bio: "",
    github: "",
    linkedin: "",
    email: "",
    photo: "",
  },
  {
    name: "Raditya Kemal Thooriq",
    nim: "103012430039",
    color: "#f59e0b",
    role: "",
    bio: "",
    github: "",
    linkedin: "",
    email: "",
    photo: "",
  },
  {
    name: "Akbar Rizqullah Putra Susanto",
    nim: "103012430043",
    color: "#16a34a",
    role: "",
    bio: "",
    github: "",
    linkedin: "",
    email: "",
    photo: "",
  },
];

const PRODI = "S1 Informatika";
const KELAS = "IF-48-07";

function esc(s) {
  const d = document.createElement("div");
  d.textContent = s == null ? "" : String(s);
  return d.innerHTML;
}

function initials(name) {
  const parts = name.trim().split(/\s+/);
  return (parts[0][0] + (parts.length > 1 ? parts[parts.length - 1][0] : "")).toUpperCase();
}

function link(url, label) {
  return url ? `<a class="team-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer">${label}</a>` : "";
}

function card(m) {
  const avatar = m.photo
    ? `<img class="team-avatar" src="${esc(m.photo)}" alt="Foto ${esc(m.name)}" loading="lazy" />`
    : `<div class="team-avatar" aria-hidden="true">${esc(initials(m.name))}</div>`;
  const links = [
    link(m.github, "GitHub"),
    link(m.linkedin, "LinkedIn"),
    m.email ? link("mailto:" + m.email, "Email") : "",
  ].join("");
  return `
    <article class="team-card" style="--accent:${esc(m.color)}">
      <div class="team-banner"></div>
      <div class="team-card-body">
        ${avatar}
        <h3 class="team-name">${esc(m.name)}</h3>
        ${m.role ? `<p class="team-role">${esc(m.role)}</p>` : ""}
        <p class="team-nim"><span>NIM</span> ${esc(m.nim)}</p>
        ${m.bio ? `<p class="team-bio">${esc(m.bio)}</p>` : ""}
        <dl class="team-meta">
          <div><dt>Program Studi</dt><dd>${esc(PRODI)}</dd></div>
          <div><dt>Kelas</dt><dd>${esc(KELAS)}</dd></div>
        </dl>
        ${links ? `<div class="team-links">${links}</div>` : ""}
      </div>
    </article>`;
}

document.getElementById("team-grid").innerHTML = MEMBERS.map(card).join("");
