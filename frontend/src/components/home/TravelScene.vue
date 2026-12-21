<template>
  <svg
    viewBox="0 0 400 180"
    preserveAspectRatio="none"
    shape-rendering="crispEdges"
    aria-hidden="true"
  >
    <defs>
      <linearGradient id="sky" x2="0" y2="1">
        <stop stop-color="#9fd9ed" />
        <stop offset=".65" stop-color="#fff6d5" />
      </linearGradient>
      <linearGradient id="mist">
        <stop stop-color="#fcfbef" />
        <stop offset=".33" stop-color="#fcfbef" stop-opacity=".94" />
        <stop offset=".68" stop-color="#fcfbef" stop-opacity="0" />
      </linearGradient>
      <path id="cloud" fill="#fffef5" d="M0 0v-2h4v-3h6v-4h4v-3h9v3h4v5h7v2h4v2z" />
      <g id="fir">
        <path fill="#76513d" d="M-1 0v-7h3v7z" />
        <path fill="#226654" d="M-7-4v-4h2v-4h-1v-2h3v-5h2v-4h3v4h2v5h3v2H6v4h2v4z" />
        <path fill="#49946a" d="M-6-7v-1h2v-5h2v-4h2v-3h1v8h2v3h-4v2z" />
      </g>
      <path id="flower" fill="#fffdf2" d="M0 0h1v1h1v1H1v1H0V2h-1V1h1z" />
    </defs>
    <path fill="url(#sky)" d="M0 0h400v180H0z" />
    <circle fill="#fff0a9" cx="337" cy="42" r="18" />
    <g class="clouds">
      <use href="#cloud" x="155" y="34" />
      <use href="#cloud" x="318" y="54" />
      <use href="#cloud" x="354" y="27" />
      <use href="#cloud" transform="translate(204 63) scale(.7)" />
    </g>
    <path
      fill="#92c5cb"
      d="M0 110V80h150v6h17v-8h12v-6h9v6h10v6h12v-9h9v-7h8v-6h6v-7h8v7h6v7h8v6h7v6h20v-7h12v-5h9v7h13v7h12v-9h9v-7h9v-8h8v-6h7v7h7v7h9v7h23v36z"
    />
    <path
      fill="#f5f9ed"
      d="M220 69h7v-7h6v-7h8v7h6v7h-9v-4h-5v4zM346 60h8v-7h7v7h6v6h-10v-3h-5v4h-6z"
    />
    <path
      fill="#599f8c"
      d="M0 116V82h175v6h18v6h21v-6h9v-4h10v6h14v7h55v-5h16v-5h19v-5h13v-4h19v-7h31v45z"
    />
    <path fill="#72c7d1" d="M0 103h400v54H0z" />
    <path
      fill="#367e6b"
      d="M0 109V93h171v-5h19v7h14v3h18v4h20v4h-31v3zm305-6h18v-4h12v-6h23v-4h42v18h-95z"
    />
    <path
      stroke="#d7f4e6"
      d="M160 112h26m5 0h20m7-4h12m10-3h23m-73 17h47m6-6h24m-37 12h40m52-17h18m-6 5h38"
    />
    <g class="boat">
      <path fill="#fffced" d="M221 116h8v-11zM231 116h5l-5-7z" />
      <path fill="#995733" d="M220 117h17l-3 2h-11z" />
    </g>
    <path fill="url(#mist)" d="M0 0h400v180H0z" />
    <path
      fill="#81b574"
      d="M0 137h20v5h30v6h94v-4h50v-5h26v-5h21v-5h28v-4h54v-5h22v-5h15v-7h40v72H0z"
    />
    <g
      v-for="(x, i) in [340, 355, 377, 397]"
      :key="x"
      :transform="'translate(' + x + ' ' + (128 - i * 2) + ') scale(' + (1.3 + i * 0.61) + ')'"
    >
      <use href="#fir" />
    </g>
    <path fill="#b8d780" d="M0 148h62v4h71v-3h61v-4h34v-5h32v-4h72v-5h68v49H0z" />
    <path
      fill="#fae0a2"
      d="M134 180v-6h27v-5h36v-5h36v-6h32v-5h24v-6h-13v-5h-9v-4h15v4h20v5h11v10h-14v6h-25v6h-18v5h-13v6z"
    />
    <path
      fill="#8ab967"
      d="M256 148h72v4h-72zM0 146h19v9h18v6h17v8h23v11H0zm400-9h-22v9h-15v9h-18v9h-17v16h72z"
    />
    <use href="#fir" transform="translate(5 159) scale(2.2)" />
    <use href="#fir" transform="translate(22 166) scale(1.3)" />
    <g
      v-for="n in 58"
      :key="n"
      :transform="'translate(' + ((n * 71) % 400) + ' ' + (153 + ((n * 17) % 25)) + ')'"
    >
      <use v-if="n % 3 === 0" href="#flower" />
      <path v-else stroke="#6da95c" d="M0 0v-2m2 2v-1" />
    </g>
    <path
      fill="none"
      stroke="#457d82"
      stroke-dasharray="2 2"
      stroke-width=".55"
      shape-rendering="geometricPrecision"
      d="M188 49Q225 47 234 30C242 12 218 20 236 29Q250 37 270 18"
    />
    <path fill="#245746" d="M265 14l18-5-8 16-2-8z" />
    <path fill="#fff" d="M273 17l10-8-12 7z" />
  </svg>
</template>
<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .clouds {
    animation: drift 26s ease-in-out infinite alternate;
  }
  .boat {
    animation: drift 18s ease-in-out infinite alternate-reverse;
  }
}
@keyframes drift {
  to {
    transform: translateX(15px);
  }
}
</style>
