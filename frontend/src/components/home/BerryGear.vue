<script setup>
defineProps({ item: { type: String, required: true } })
</script>

<template>
  <g :data-item="item">
    <!-- 머리 장식: 베리의 귀와 머리 위에 맞춘 픽셀 도형 -->
    <g v-if="item === 'beanie'">
      <path fill="#b974b4" d="M65 31v-7h4v-4h6v-2h6v2h6v4h4v7h3v4H62v-4z" />
      <path fill="#f5d7ee" d="M75 18v-2h6v5h-6z" />
      <path fill="#efd6dc" stroke="none" d="M64 29h28v4H64z" />
      <path stroke="#8e4b84" stroke-width="1" d="M70 25v4m8-7v7m8-4v4" />
    </g>
    <g v-else-if="item === 'sunhat'">
      <path fill="#f5d28a" d="M59 31h8v-6h3v-4h16v4h3v6h8v5H59z" />
      <path fill="#90bdcc" d="M67 27h22v4H67z" />
      <path fill="#ffefb8" stroke="none" d="M71 23h13v3H71zM61 32h34v2H61z" />
      <path stroke="#b48543" stroke-width="1" d="M65 34h4m4 0h4m4 0h4m4 0h4" />
    </g>
    <g v-else-if="item === 'flower'">
      <path fill="#9bba68" d="M87 33v-5h5v5h6v4h-7v-2z" />
      <path fill="#e69ac2" d="M90 21h5v3h4v6h-4v4h-5v-4h-4v-6h4z" />
      <path fill="#ffe6a2" stroke="none" d="M91 25h4v4h-4z" />
      <path fill="#ffe2ee" stroke="none" d="M91 22h3v2h-3z" />
    </g>
    <g v-else-if="item === 'beret'">
      <path fill="#b94c53" d="M61 29v-5h5v-3h7v-3h12v2h7v3h4v5h-4v4H64v-3z" />
      <path fill="#d97776" stroke="none" d="M68 23h7v-3h9v2h6v3H68z" />
      <path fill="#873845" stroke="none" d="M64 28h28v3H64z" />
      <path fill="none" d="M79 18v-2h4" />
    </g>
    <g v-else-if="item === 'santa-hat'">
      <path fill="#c74748" d="M64 30v-6h4v-4h4v-3h10v2h5v4h5v4h5v6h-7v-3z" />
      <path fill="#ee7977" stroke="none" d="M70 22h4v-3h7v3h-5v3h-6z" />
      <path fill="#fff5e7" d="M62 29h32v6H62zM95 30h6v2h2v4h-8v-2h-2v-3h2z" />
      <path fill="#d8e3e2" stroke="none" d="M65 33h26v1H65zm32 2h5v1h-5z" />
    </g>
    <g v-else-if="item === 'reindeer-antlers'" fill="#aa7349">
      <path d="M65 29h-4v-5h-5v-3h-3v-5h4v4h4v-3h4v7h3v5z" />
      <path
        transform="translate(156 0) scale(-1 1)"
        d="M65 29h-4v-5h-5v-3h-3v-5h4v4h4v-3h4v7h3v5z"
      />
      <path fill="#d8a779" stroke="none" d="M55 17h1v3h-1zm7 1h2v5h-2zm39-1h-1v3h1zm-7 1h-2v5h2z" />
    </g>

    <!-- 얼굴 소품 -->
    <g v-else-if="item === 'blush'" stroke="none">
      <path fill="#e49da4" d="M60 49h8v4h-8zm28 0h8v4h-8z" />
      <path fill="#f4b9bb" d="M61 49h3v2h-3zm28 0h3v2h-3z" />
    </g>
    <g v-else-if="item === 'goggles'">
      <path fill="#384e70" d="M57 41h4v-3h34v3h4v7h-4v4H83v-2H73v2H61v-4h-4z" />
      <path fill="#97dce9" stroke="none" d="M62 40h14v8H63v-2h-1zm18 0h14v6h-1v2H80z" />
      <path stroke="#eafaff" stroke-width="1" d="M64 45l4-4m14 4 4-4" />
    </g>
    <g v-else-if="item === 'monocle'" fill="none">
      <path stroke="#463444" d="M84 39h10v2h2v10h-2v2H84v-2h-2V41h2z" />
      <path stroke="#e8bd61" stroke-width="1" d="M85 40h8v2h2v8h-2v2h-8v-2h-2v-8h2z" />
      <path stroke="#e8bd61" stroke-width="1" d="M95 49v5h3v4h-3v2" />
    </g>
    <g v-else-if="item === 'star-glasses'" fill="#765eae">
      <path d="M66 38h3v3h3v2h4v3h-2v2h-3v4h-3v-2h-2v2h-3v-4h-3v-2h-2v-3h5v-2h3z" />
      <path
        transform="translate(22 0)"
        d="M66 38h3v3h3v2h4v3h-2v2h-3v4h-3v-2h-2v2h-3v-4h-3v-2h-2v-3h5v-2h3z"
      />
      <path fill="none" d="M76 44h4" />
      <path stroke="#e5d9ff" stroke-width="1" d="M64 45l4-4m18 4 4-4" />
    </g>
    <g v-else-if="item === 'santa-beard'">
      <path fill="#f9f7ed" d="M63 50h5v2h5v3h10v-3h5v-2h5v6h-3v4h-4v3H72v-3h-4v-4h-5z" />
      <path
        fill="#d8e2e4"
        stroke="none"
        d="M66 54h4v4h4v3h9v-3h5v-4h3v2h-3v4h-4v2H73v-2h-4v-4h-3z"
      />
      <path fill="#fffdf7" stroke="none" d="M71 53h4v2h6v-2h4v4H71z" />
    </g>
    <g v-else-if="item === 'red-nose'">
      <path fill="#dc4343" stroke="#73363d" d="M76 50h4v1h2v3h-2v2h-4v-2h-2v-3h2z" />
      <path fill="#ffb0a0" stroke="none" d="M76 51h3v2h-3z" />
    </g>

    <!-- 목 장식 -->
    <g v-else-if="item === 'bow'">
      <path fill="#e17c9d" d="M66 59h5v2h5v2h4v-2h5v-2h5v10h-5v-2h-5v-2h-4v2h-5v2h-5z" />
      <path fill="#f9c9d5" d="M75 62h6v5h-6z" />
      <path stroke="#fce3ea" stroke-width="1" d="M68 61h4m13 0h3" />
    </g>
    <g v-else-if="item === 'compass'">
      <path fill="none" stroke="#947047" d="M69 58l6 10h6l6-10" />
      <path fill="#e6b85d" d="M74 65h8v2h2v6h-2v2h-8v-2h-2v-6h2z" />
      <path fill="#fff1c6" stroke="none" d="M75 67h6v6h-6z" />
      <path fill="#c84d5b" stroke="none" d="M78 67h2v3h-2v2h-2v-3h2z" />
    </g>
    <g v-else-if="item === 'blue-scarf'">
      <path fill="#67b7d6" d="M66 58h23v7h-5v10h-7V65H66z" />
      <path fill="#e3f3fa" stroke="none" d="M68 60h19v2H68zm11 8h3v2h-3zm0 4h3v2h-3z" />
      <path stroke="#3b7298" stroke-width="1" d="M79 75v2m3-2v2" />
    </g>
    <g v-else-if="item === 'shell-necklace'">
      <path fill="none" stroke="#cf9e55" d="M69 58l6 10h6l6-10" />
      <path fill="#f7d9bf" d="M74 66h3v-2h3v2h3v2h2v4h-2v2H73v-2h-2v-4h3z" />
      <path fill="none" stroke="#d88f86" stroke-width="1" d="M75 68l2 4m2-6v6m3-4-2 4" />
    </g>
    <g v-else-if="item === 'christmas-bell'">
      <path fill="#3d805b" d="M66 58h23v6H66z" />
      <path fill="#dc5053" stroke="none" d="M72 60h5v3h-5zm7 0h5v3h-5z" />
      <path fill="#edbd50" d="M76 63h4v2h2v4h1v2H73v-2h1v-4h2z" />
      <path fill="#ffe6a1" stroke="none" d="M76 65h2v4h-2z" />
      <path fill="#a77935" stroke="none" d="M77 71h2v2h-2z" />
    </g>

    <!-- 옷은 몸통과 앞발 사이에서 기존 가방끈·목 장식과 함께 착용된다. -->
    <g v-else-if="item === 'sailor'">
      <path fill="#edf4f4" d="M67 60h22v7h2v6h-5v3H70v-3h-5v-6h2z" />
      <path
        fill="#426c9b"
        stroke="none"
        d="M69 61h18v4h-4v3h-4v2h-2v-2h-4v-3h-4zM66 70h4v2h-4zm20 0h4v2h-4z"
      />
      <path fill="#c55c5c" stroke="none" d="M74 65h3v2h2v-2h3v4h-8z" />
      <path stroke="#426c9b" stroke-width="1" d="M72 74h12" />
    </g>
    <g v-else-if="item === 'raincoat'">
      <path fill="#f5c54f" d="M67 60h22v6h2v8h-5v3H70v-3h-5v-8h2z" />
      <path
        fill="#ffe192"
        stroke="none"
        d="M68 62h7v3h-7zm13 0h7v3h-7zM69 70h5v4h-5zm13 0h5v4h-5z"
      />
      <path stroke="#b48231" stroke-width="1" d="M78 62v14" />
      <path fill="#7f6136" stroke="none" d="M79 66h2v2h-2zm0 5h2v2h-2z" />
    </g>
    <g v-else-if="item === 'denim'">
      <path fill="#507eaa" d="M67 60h22v7h2v7h-5v2H70v-2h-5v-7h2z" />
      <path fill="#b8d8e5" stroke="none" d="M69 61h7v3h-2v3h-5zm11 0h7v6h-5v-3h-2z" />
      <path fill="#eee8cf" stroke="none" d="M76 64h4v11h-4z" />
      <path stroke="#d4e3e5" stroke-width="1" d="M69 70h5v4h-5zm13 0h5v4h-5z" />
    </g>
    <g v-else-if="item === 'knit'">
      <path fill="#bb6d62" d="M67 60h22v7h2v6h-5v3H70v-3h-5v-6h2z" />
      <path
        fill="#ffe5b5"
        stroke="none"
        d="M69 63h4v2h3v2h4v-2h3v-2h4v3h-3v3h-4v2h-4v-2h-4v-3h-3zM71 73h14v2H71z"
      />
      <path fill="#d9957a" stroke="none" d="M69 61h18v2H69zm-2 8h3v3h-3zm20 0h3v3h-3z" />
    </g>
    <g v-else-if="item === 'vest'">
      <path fill="#738d51" d="M67 60h22v7h2v6h-5v3H70v-3h-5v-6h2z" />
      <path fill="#ebd6ad" stroke="none" d="M75 61h6v14h-6z" />
      <path fill="#b8a06b" d="M69 67h5v5h-5zm13 0h5v5h-5z" />
      <path fill="#f5dfa4" stroke="none" d="M69 67h5v2h-5zm13 0h5v2h-5z" />
      <path stroke="#4c613d" stroke-width="1" d="M78 65v10" />
    </g>
    <g v-else-if="item === 'santa-coat'">
      <path fill="#dc4e4e" d="M67 60h22v7h2v7h-5v3H70v-3h-5v-7h2z" />
      <path
        fill="#fff5e7"
        stroke="none"
        d="M68 60h7v3h-7zm13 0h7v3h-7zM76 63h4v9h-4zM70 75h16v2H70zM65 71h5v3h-5zm21 0h5v3h-5z"
      />
      <path fill="#303849" stroke="none" d="M69 72h18v3H69z" />
      <path fill="#f2c65c" stroke="none" d="M76 71h5v5h-5zm1 1v3h3v-3z" fill-rule="evenodd" />
    </g>

    <!-- 가방은 등 뒤쪽 오른편에 놓인다. -->
    <g v-else-if="item === 'tote'">
      <path fill="none" stroke="#8b6b4e" d="M91 59v-7h10v7" />
      <path fill="#f1e0bd" d="M87 58h17v17H89v-3h-2z" />
      <path fill="#78a4ac" stroke="none" d="M89 61h13v3H89zm0 9h13v3H89z" />
      <path fill="#c97871" stroke="none" d="M92 65h3v1h2v-1h3v3h-2v2h-3v-2h-3z" />
    </g>
    <g v-else-if="item === 'duffel'">
      <path fill="none" d="M91 64v-7h9v7" />
      <path fill="#b7a1d9" d="M87 63h15v2h3v10H85V65h2z" />
      <path fill="#e8d5ba" stroke="none" d="M93 64h2v9h-2zm5 0h2v9h-2z" />
      <path stroke="#795fa7" stroke-width="1" d="M87 68h16" />
    </g>
    <g v-else-if="item === 'picnic'">
      <path fill="none" stroke="#8f633b" d="M91 61v-7h10v7" />
      <path fill="#c79557" d="M87 60h18v5h-2v11H89V65h-2z" />
      <path fill="#edc686" stroke="none" d="M90 66h12v2H90zm0 4h12v2H90zm2-2h2v2h-2zm6 0h2v2h-2z" />
      <path fill="#d66f65" stroke="none" d="M89 61h14v3H89z" />
      <path fill="#fff2d5" stroke="none" d="M90 61h3v3h-3zm6 0h3v3h-3z" />
    </g>
    <g v-else-if="item === 'satchel'">
      <path fill="#af7856" d="M91 61h12v15H90V65h1z" />
      <path fill="#dca578" d="M90 61h14v7h-5v2h-4v-2h-5z" />
      <path fill="#f6d18b" d="M96 67h3v4h-3z" />
      <path stroke="#885843" stroke-width="1" d="M92 73h9" />
    </g>
    <g v-else-if="item === 'gift-sack'">
      <path fill="#519367" d="M90 57h4v-5h7v4h3v4h-4v2h4v4h2v8h-2v3H89v-3h-3v-8h3v-4h3v-2h-4z" />
      <path fill="#df5b56" d="M91 58h11v4H91z" />
      <path fill="#86bd89" stroke="none" d="M91 65h4v7h-4zM97 73h5v2h-5z" />
      <path fill="#f4d98c" stroke="none" d="M98 65h2v2h2v2h-2v2h-2v-2h-2v-2h2z" />
    </g>
  </g>
</template>
