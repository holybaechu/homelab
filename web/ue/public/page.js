const languages = document.querySelectorAll(".language button")
let activeCopy

function clearFeedback() {
  if (!activeCopy) return
  const { cell, message, selected, timer } = activeCopy
  clearTimeout(timer)
  const selection = window.getSelection()
  if (selected && selection.containsNode(selected, true) && selection.toString() === selected.textContent) {
    selection.removeAllRanges()
  }
  cell.classList.remove("copied")
  message.textContent = ""
  activeCopy = null
}

for (const button of languages) {
  button.addEventListener("click", () => {
    clearFeedback()
    document.documentElement.lang = button.lang
    document.title = button.lang === "ko" ? "U_E BMS Pack | 다운로드 미러" : "U_E BMS Pack | Download mirror"
    for (const option of languages) {
      option.setAttribute("aria-pressed", option === button)
    }
  })
}

for (const button of document.querySelectorAll(".checksum button")) {
  button.addEventListener("click", async () => {
    const cell = button.closest("td")
    const code = cell.querySelector("code")
    const message = cell.querySelector('[role="status"]')
    const ko = document.documentElement.lang === "ko"
    clearFeedback()
    const copy = { cell, message }
    activeCopy = copy
    try {
      await navigator.clipboard.writeText(code.textContent)
    } catch {
      if (activeCopy !== copy) return
      window.getSelection().selectAllChildren(code)
      copy.selected = code
      message.textContent = ko ? "선택된 MD5를 직접 복사하세요." : "Copy the selected MD5 manually."
      cell.scrollIntoView({ block: "nearest" })
      return
    }
    if (activeCopy !== copy) return
    cell.classList.add("copied")
    message.textContent = ko ? "MD5를 복사했습니다." : "MD5 copied."
    copy.timer = setTimeout(clearFeedback, 2000)
  })
}
