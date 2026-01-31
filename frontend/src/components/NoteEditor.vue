<script setup lang="ts">
import { ref, watch, onBeforeUnmount } from 'vue';
import { useEditor, EditorContent } from '@tiptap/vue-3';
import StarterKit from '@tiptap/starter-kit';
import Image from '@tiptap/extension-image';
import Link from '@tiptap/extension-link';
import Underline from '@tiptap/extension-underline';
import TextAlign from '@tiptap/extension-text-align';
import { TextStyle } from '@tiptap/extension-text-style';
import Color from '@tiptap/extension-color';
import { Table } from '@tiptap/extension-table';
import TableRow from '@tiptap/extension-table-row';
import TableCell from '@tiptap/extension-table-cell';
import TableHeader from '@tiptap/extension-table-header';
import { FontSize } from '../extensions/FontSize';
import api from '../api';
import type { Note, Notebook } from '../api';

const props = defineProps<{
  note?: Note | null;
  notebook?: Notebook | null;
}>();

const emit = defineEmits<{
  (e: 'note-updated'): void;
}>();

const form = ref({
  title: '',
  content: ''
});

const editor = useEditor({
  content: '',
  extensions: [
    StarterKit,
    Image.configure({
      allowBase64: true,
    }),
    Link.configure({
      openOnClick: false,
    }),
    Underline,
    TextAlign.configure({
      types: ['heading', 'paragraph'],
    }),
    TextStyle,
    Color,
    FontSize,
    Table.configure({
      resizable: true,
    }),
    TableRow,
    TableHeader,
    TableCell,
  ],
  editorProps: {
    attributes: {
      class: 'prose prose-sm sm:prose lg:prose-lg xl:prose-2xl max-w-none w-full focus:outline-none h-full p-4 overflow-y-auto',
    },
    handlePaste: (view, event, slice) => {
      const items = Array.from(event.clipboardData?.items || []);
      const item = items.find(item => item.type.indexOf('image') === 0);

      if (item) {
        event.preventDefault();
        const file = item.getAsFile();
        if (file) {
          const reader = new FileReader();
          reader.onload = (e) => {
            const src = e.target?.result as string;
            if (src) {
              const { schema } = view.state;
              const node = schema.nodes.image.create({ src });
              const transaction = view.state.tr.replaceSelectionWith(node);
              view.dispatch(transaction);
            }
          };
          reader.readAsDataURL(file);
          return true;
        }
      }
      return false;
    },
  },
  onUpdate: () => {
    if (editor.value) {
      form.value.content = editor.value.getHTML();
    }
  },
});

watch(() => props.note, (newNote) => {
  if (newNote) {
    form.value = {
      title: newNote.title,
      content: newNote.content || ''
    };
    editor.value?.commands.setContent(newNote.content || '');
    editor.value?.commands.focus();
  } else {
    // If we are just switching to "new note" mode (note is null),
    // we might want to clear, but we should also check if we are switching notebooks
    form.value = { title: '', content: '' };
    editor.value?.commands.setContent('');
    editor.value?.commands.focus();
  }
});

// Watch notebook changes to reset form when switching notebooks in creation mode
watch(() => props.notebook, (newNotebook) => {
  if (newNotebook && !props.note) {
    form.value = { title: '', content: '' };
    editor.value?.commands.setContent('');
    editor.value?.commands.focus();
  }
});

const isSaving = ref(false);

const saveNote = async () => {
  isSaving.value = true;
  try {
    if (props.note) {
      await api.updateNote(props.note.id, form.value);
    } else if (props.notebook) {
      await api.createNote(props.notebook.id, form.value);
    }
    emit('note-updated');
  } catch (error) {
    console.error('Failed to save note:', error);
    alert('Failed to save note. Please try again.');
  } finally {
    isSaving.value = false;
  }
};

const fileInput = ref<HTMLInputElement | null>(null);

const triggerImageUpload = () => {
  fileInput.value?.click();
};

const handleImageUpload = (event: Event) => {
  const target = event.target as HTMLInputElement;
  const file = target.files?.[0];
  if (file) {
    const reader = new FileReader();
    reader.onload = (e) => {
      const src = e.target?.result as string;
      if (src && editor.value) {
        editor.value.chain().focus().setImage({ src }).run();
      }
    };
    reader.readAsDataURL(file);
  }
  // Reset input so same file can be selected again if needed
  target.value = '';
};

const setLink = () => {
  if (!editor.value) return;
  const previousUrl = editor.value.getAttributes('link').href;
  const url = window.prompt('URL', previousUrl);

  // cancelled
  if (url === null) {
    return;
  }

  // empty
  if (url === '') {
    editor.value.chain().focus().extendMarkRange('link').unsetLink().run();
    return;
  }

  // update
  editor.value.chain().focus().extendMarkRange('link').setLink({ href: url }).run();
};

onBeforeUnmount(() => {
  editor.value?.destroy();
});
</script>

<template>
  <div class="h-full flex flex-col bg-white">
    <div v-if="note || notebook" class="flex flex-col h-full p-4">
      <div class="mb-4 flex justify-between items-start gap-4">
        <textarea
          v-model="form.title"
          placeholder="Note Title"
          rows="1"
          @input="(e) => { const target = e.target as HTMLTextAreaElement; target.style.height = 'auto'; target.style.height = target.scrollHeight + 'px'; }"
          class="text-lg font-bold w-full border-b border-gray-300 focus:outline-none focus:border-blue-500 py-2 resize-none overflow-hidden bg-transparent"
        ></textarea>
        <button
          @click="saveNote"
          :disabled="isSaving"
          class="bg-blue-500 text-white px-4 py-2 rounded hover:bg-blue-600 whitespace-nowrap h-10 disabled:bg-blue-300 disabled:cursor-not-allowed"
        >
          {{ isSaving ? 'Saving...' : 'Save' }}
        </button>
      </div>

      <!-- Toolbar -->
      <div v-if="editor" class="border border-b-0 border-gray-200 bg-gray-50 p-2 flex gap-1 flex-wrap items-center rounded-t">
        <!-- Text Styles -->
        <button @click="editor.chain().focus().toggleBold().run()" :class="{ 'bg-gray-300': editor.isActive('bold') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Bold">B</button>
        <button @click="editor.chain().focus().toggleItalic().run()" :class="{ 'bg-gray-300': editor.isActive('italic') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Italic">I</button>
        <button @click="editor.chain().focus().toggleUnderline().run()" :class="{ 'bg-gray-300': editor.isActive('underline') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Underline">U</button>
        <button @click="editor.chain().focus().toggleStrike().run()" :class="{ 'bg-gray-300': editor.isActive('strike') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Strike">S</button>
        <div class="w-px h-6 bg-gray-300 mx-1"></div>

        <!-- Headings & Font Size -->
        <button @click="editor.chain().focus().toggleHeading({ level: 1 }).run()" :class="{ 'bg-gray-300': editor.isActive('heading', { level: 1 }) }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Heading 1">H1</button>
        <button @click="editor.chain().focus().toggleHeading({ level: 2 }).run()" :class="{ 'bg-gray-300': editor.isActive('heading', { level: 2 }) }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Heading 2">H2</button>
        <button @click="editor.chain().focus().setFontSize('12px').run()" :class="{ 'bg-gray-300': editor.getAttributes('textStyle').fontSize === '12px' }" class="p-1 rounded hover:bg-gray-200 text-xs" title="Small">A↓</button>
        <button @click="editor.chain().focus().unsetFontSize().run()" class="p-1 rounded hover:bg-gray-200 text-sm" title="Normal">A</button>
        <button @click="editor.chain().focus().setFontSize('20px').run()" :class="{ 'bg-gray-300': editor.getAttributes('textStyle').fontSize === '20px' }" class="p-1 rounded hover:bg-gray-200 text-lg" title="Large">A↑</button>
        <div class="w-px h-6 bg-gray-300 mx-1"></div>

        <!-- Alignment -->
        <button @click="editor.chain().focus().setTextAlign('left').run()" :class="{ 'bg-gray-300': editor.isActive({ textAlign: 'left' }) }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Align Left">L</button>
        <button @click="editor.chain().focus().setTextAlign('center').run()" :class="{ 'bg-gray-300': editor.isActive({ textAlign: 'center' }) }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Align Center">C</button>
        <button @click="editor.chain().focus().setTextAlign('right').run()" :class="{ 'bg-gray-300': editor.isActive({ textAlign: 'right' }) }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Align Right">R</button>
        <div class="w-px h-6 bg-gray-300 mx-1"></div>

        <!-- Lists & Indent -->
        <button @click="editor.chain().focus().toggleBulletList().run()" :class="{ 'bg-gray-300': editor.isActive('bulletList') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Bullet List">•</button>
        <button @click="editor.chain().focus().toggleOrderedList().run()" :class="{ 'bg-gray-300': editor.isActive('orderedList') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Ordered List">1.</button>
        <button @click="editor.chain().focus().toggleBlockquote().run()" :class="{ 'bg-gray-300': editor.isActive('blockquote') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Blockquote">""</button>
        <div class="w-px h-6 bg-gray-300 mx-1"></div>

        <!-- Extras -->
        <button @click="setLink" :class="{ 'bg-gray-300': editor.isActive('link') }" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Link">🔗</button>
        <button @click="triggerImageUpload" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Insert Image">📷</button>
        <button @click="editor.chain().focus().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run()" class="p-1 rounded hover:bg-gray-200 min-w-[28px]" title="Insert Table">▦</button>
        <input
          type="file"
          ref="fileInput"
          @change="handleImageUpload"
          class="hidden"
          accept="image/*"
        />
      </div>

      <editor-content
        :editor="editor"
        class="flex-1 w-full border border-gray-200 rounded-b bg-gray-50 overflow-hidden flex flex-col"
      />
    </div>
    <div v-else class="flex items-center justify-center h-full text-gray-400">
      Select a note or notebook to start writing.
    </div>
  </div>
</template>

<style>
/* Basic styling for Tiptap editor content */
.ProseMirror {
  height: 100%;
  outline: none;
  padding: 1rem;
}

.ProseMirror img {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
}

.ProseMirror a {
  color: #2563eb;
  text-decoration: underline;
  cursor: pointer;
}

/* Table Styles */
.ProseMirror table {
  border-collapse: collapse;
  table-layout: fixed;
  width: 100%;
  margin: 0;
  overflow: hidden;
}

.ProseMirror td,
.ProseMirror th {
  min-width: 1em;
  border: 2px solid #ced4da;
  padding: 3px 5px;
  vertical-align: top;
  box-sizing: border-box;
  position: relative;
}

.ProseMirror th {
  font-weight: bold;
  text-align: left;
  background-color: #f1f3f5;
}

.ProseMirror .selectedCell:after {
  z-index: 2;
  position: absolute;
  content: "";
  left: 0; right: 0; top: 0; bottom: 0;
  background: rgba(200, 200, 255, 0.4);
  pointer-events: none;
}

.ProseMirror .column-resize-handle {
  position: absolute;
  right: -2px;
  top: 0;
  bottom: 0;
  width: 4px;
  background-color: #adf;
  pointer-events: none;
}
</style>
