<template>
  <div class="rounded-xl border border-gray-300 bg-white focus-within:ring-2 focus-within:ring-[#8B4000]">
    <div v-if="editor" role="toolbar" aria-label="Text formatting"
      class="sticky top-0 z-[5] flex flex-wrap items-center gap-1 border-b border-gray-200 bg-gray-50 rounded-t-xl p-2">
      <template v-for="(group, index) in buttons" :key="index">
        <span v-if="index" class="mx-1 h-6 w-px bg-gray-300" aria-hidden="true"></span>
        <button v-for="button in group" :key="button.title" type="button" :title="button.title" :aria-label="button.title"
          :aria-pressed="button.active ? button.active() : undefined" :disabled="button.disabled?.()"
          class="flex h-9 min-w-[2.25rem] items-center justify-center rounded-md px-2 text-sm text-gray-700 hover:bg-gray-200 disabled:opacity-40"
          :class="{ 'bg-[#8B4000] text-white hover:bg-[#8B4000]': button.active?.() }" @click="button.run">
          <svg v-if="button.lines" class="h-4 w-4" viewBox="0 0 16 16" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
            <path :d="button.lines" />
          </svg>
          <span v-else :class="button.labelClass">{{ button.label }}</span>
        </button>
      </template>
    </div>

    <form v-if="linkOpen" class="flex flex-wrap items-center gap-2 border-b border-gray-200 bg-blue-50 p-2" @submit.prevent="applyLink">
      <label for="rte-link" class="text-sm font-medium text-gray-700">Link to</label>
      <input id="rte-link" ref="linkInput" v-model.trim="linkUrl" type="text" placeholder="https://..."
        class="min-w-[12rem] flex-1 rounded-md border border-gray-300 px-3 py-1.5 text-sm" />
      <button type="submit" class="rounded-md bg-[#8B4000] px-3 py-1.5 text-sm font-medium text-white">Save link</button>
      <button type="button" class="px-2 py-1.5 text-sm text-gray-600" @click="linkOpen = false">Cancel</button>
    </form>

    <div v-if="editor?.isActive('image')" class="flex flex-wrap items-center gap-2 border-b border-gray-200 bg-blue-50 p-2">
      <label for="rte-alt" class="text-sm font-medium text-gray-700">Describe the picture</label>
      <input id="rte-alt" :value="editor.getAttributes('image').alt || ''" type="text" maxlength="200"
        placeholder="Read aloud to people who cannot see it"
        class="min-w-[12rem] flex-1 rounded-md border border-gray-300 px-3 py-1.5 text-sm"
        @input="editor.commands.updateAttributes('image', { alt: $event.target.value })" />
      <button type="button" class="px-2 py-1.5 text-sm font-medium text-red-600"
        @click="editor.chain().focus().deleteSelection().run()">Remove picture</button>
    </div>

    <EditorContent :editor="editor" />
    <input ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp,image/gif" class="hidden" @change="onFilePicked" />
  </div>
</template>

<script setup>
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { EditorContent, useEditor } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Image from '@tiptap/extension-image'
import Link from '@tiptap/extension-link'
import TextAlign from '@tiptap/extension-text-align'
import { useToast } from 'vue-toastification'
import { textToHtml } from '@/utils/richText'
import { apiErrorMessage } from '@/utils/filters'

const props = defineProps({
  modelValue: { type: String, default: '' },
  // async (File) => url of the stored picture
  uploadImage: { type: Function, required: true }
})
const emit = defineEmits(['update:modelValue'])
const toast = useToast()

let emitted = null
const editor = useEditor({
  content: textToHtml(props.modelValue),
  extensions: [
    StarterKit.configure({ heading: { levels: [2, 3] } }),
    Image,
    Link.configure({ openOnClick: false }),
    TextAlign.configure({ types: ['heading', 'paragraph'] })
  ],
  editorProps: { attributes: { class: 'rte-content', role: 'textbox', 'aria-multiline': 'true', 'aria-label': 'Main content' } },
  onUpdate: ({ editor: current }) => {
    emitted = current.isEmpty ? '' : current.getHTML()
    emit('update:modelValue', emitted)
  }
})

// Only for text arriving from outside (a post finishing loading). It does not
// emit, so a post that was opened but not edited is saved back unchanged.
watch(() => props.modelValue, (value) => {
  if (value !== emitted) editor.value?.commands.setContent(textToHtml(value), false)
})

onBeforeUnmount(() => editor.value?.destroy())

const chain = () => editor.value.chain().focus()
const align = (value, title, lines) => ({
  title, lines,
  active: () => editor.value.isActive({ textAlign: value }),
  run: () => chain().setTextAlign(value).run()
})

const uploading = ref(false)
const buttons = [
  [
    { title: 'Bold', label: 'B', labelClass: 'font-bold', active: () => editor.value.isActive('bold'), run: () => chain().toggleBold().run() },
    { title: 'Italic', label: 'I', labelClass: 'italic font-serif', active: () => editor.value.isActive('italic'), run: () => chain().toggleItalic().run() },
    { title: 'Heading', label: 'H2', active: () => editor.value.isActive('heading', { level: 2 }), run: () => chain().toggleHeading({ level: 2 }).run() },
    { title: 'Smaller heading', label: 'H3', active: () => editor.value.isActive('heading', { level: 3 }), run: () => chain().toggleHeading({ level: 3 }).run() }
  ],
  [
    { title: 'Bulleted list', label: '• List', active: () => editor.value.isActive('bulletList'), run: () => chain().toggleBulletList().run() },
    { title: 'Numbered list', label: '1. List', active: () => editor.value.isActive('orderedList'), run: () => chain().toggleOrderedList().run() },
    { title: 'Quote', label: 'Quote', active: () => editor.value.isActive('blockquote'), run: () => chain().toggleBlockquote().run() }
  ],
  [
    align('left', 'Align left', 'M1 3h14M1 6.5h9M1 10h14M1 13.5h9'),
    align('center', 'Centre', 'M1 3h14M3.5 6.5h9M1 10h14M3.5 13.5h9'),
    align('right', 'Align right', 'M1 3h14M6 6.5h9M1 10h14M6 13.5h9'),
    align('justify', 'Justify', 'M1 3h14M1 6.5h14M1 10h14M1 13.5h14')
  ],
  [
    { title: 'Add or edit link', label: 'Link', active: () => editor.value.isActive('link'), run: openLink },
    { title: 'Insert picture here', label: 'Picture', disabled: () => uploading.value, run: () => fileInput.value.click() }
  ],
  [
    { title: 'Undo', label: 'Undo', disabled: () => !editor.value.can().undo(), run: () => chain().undo().run() },
    { title: 'Redo', label: 'Redo', disabled: () => !editor.value.can().redo(), run: () => chain().redo().run() }
  ]
]

// ---- Links ----
const linkOpen = ref(false)
const linkUrl = ref('')
const linkInput = ref(null)

async function openLink() {
  if (editor.value.state.selection.empty && !editor.value.isActive('link')) {
    toast.info('Select the words you want to turn into a link first.')
    return
  }
  linkUrl.value = editor.value.getAttributes('link').href || ''
  linkOpen.value = true
  await nextTick()
  linkInput.value?.focus()
}

function applyLink() {
  const url = linkUrl.value
  const target = chain().extendMarkRange('link')
  if (!url) target.unsetLink().run()
  else target.setLink({ href: /^(https?:|mailto:|tel:|\/)/i.test(url) ? url : `https://${url}` }).run()
  linkOpen.value = false
}

// ---- Pictures ----
const fileInput = ref(null)

async function onFilePicked(event) {
  const file = event.target.files[0]
  event.target.value = ''
  if (!file) return
  if (file.size > 5 * 1024 * 1024) {
    toast.error('Please choose a picture smaller than 5MB')
    return
  }
  uploading.value = true
  try {
    const src = await props.uploadImage(file)
    chain().setImage({ src, alt: '' }).run()
  } catch (err) {
    console.error('Picture upload failed:', err)
    toast.error(apiErrorMessage(err, 'The picture could not be uploaded'))
  } finally {
    uploading.value = false
  }
}
</script>

<style>
.rte-content {
  min-height: 320px;
  padding: 1rem 1.25rem;
  line-height: 1.7;
  outline: none;
  text-align: justify; /* same default as the published article */
  hyphens: auto;
}
.rte-content > * + * { margin-top: 0.9rem; }
.rte-content h2 { font-size: 1.4rem; font-weight: 700; }
.rte-content h3 { font-size: 1.15rem; font-weight: 700; }
.rte-content ul { list-style: disc; padding-left: 1.5rem; }
.rte-content ol { list-style: decimal; padding-left: 1.5rem; }
.rte-content blockquote { border-left: 4px solid #8B4000; padding-left: 1rem; font-style: italic; }
.rte-content a { color: #8B4000; text-decoration: underline; }
.rte-content img { max-width: 100%; height: auto; border-radius: 0.5rem; }
.rte-content img.ProseMirror-selectednode { outline: 3px solid #8B4000; }
</style>
