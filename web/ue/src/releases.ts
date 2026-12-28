type Archive = {
  stem: string
  size: string
  md5: string
  btih: string
  btmh: string
}

export const updated = "2026-10-24"

export const releases: Record<"full" | "patch", Record<4 | 6 | 8, Archive>> = {
  full: {
    4: {
      stem: "4K U_E FULL PACK 2.3",
      size: "25.97 GB",
      md5: "bd78b68e671632ba4fd8aaac238b98c3",
      btih: "3258729d3b82cd99da2cd1ac70e60bade5151d98",
      btmh: "1220658973acface2b15ff4eae2e3cec93c9b53f8b2b41a3820b7757baf0a934f4d4",
    },
    6: {
      stem: "6K U_E FULL PACK 3.2",
      size: "44.51 GB",
      md5: "1af718abcd1479c0333e03bf7269ee44",
      btih: "2cad993e93c974a6a152d77797632792a62748b1",
      btmh: "12205167c3ef7137b6dbc7c52aa4277d88f4536a29e16703809bc6248f4717953ada",
    },
    8: {
      stem: "8K U_E FULL PACK 2.0",
      size: "4.08 GB",
      md5: "11284fb0f8def676ca3e4dc1144b79b1",
      btih: "f70f66a832a115ded6f6e1e6b08378ab30d2db4c",
      btmh: "122042f1678449a37e31e37cfcfd4be31b3e791ddab38759fe873cdbc84aa2f46d28",
    },
  },
  patch: {
    4: {
      stem: "4k 2.3",
      size: "1.94 GB",
      md5: "7bf2801e287308186800ee65b24c0307",
      btih: "c7f7cb17eb1e0a31238fddd75f0efad5848a7f45",
      btmh: "122001bfc665f87a0bae490e9b472a55f8ef11f077c5d37a7765e59159b0a4d7a2af",
    },
    6: {
      stem: "6k 3.2",
      size: "2.85 GB",
      md5: "7faf16acac1ebe05a6aba3f3a5e0a360",
      btih: "da615efddd951e5c6c151d7e1beb9447f91aca8a",
      btmh: "1220edc41a070db5be78e5efcb9a29332fed89f6f980b29d1f84997ae6517a0a31b0",
    },
    8: {
      stem: "8K 2.0",
      size: "1.64 GB",
      md5: "f0f823365c3a5f848bc1d86df8f69bba",
      btih: "c3d25927db083f66c63054434bf554b9f74f4101",
      btmh: "1220dd6c37e133a55779acc2ca8a6602547d90cfffa2b7de815354373fa5b4b311a2",
    },
  },
}
