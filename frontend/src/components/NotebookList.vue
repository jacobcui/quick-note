<script setup lang="ts">
import { ref, onMounted } from 'vue';
import api from '../api';
import type { Notebook, Note, NoteSummary } from '../api';
import ConfirmationModal from './ConfirmationModal.vue';

const notebooks = ref<Notebook[]>([]);
const newNotebookTitle = ref('');

// Modal State
const showDeleteModal = ref(false);
const deleteModalTitle = ref('');
const deleteModalMessage = ref('');
const itemToDelete = ref<number | null>(null);
const deleteType = ref<'notebook' | 'note' | null>(null);

const props = defineProps<{
  selectedNote?: Note | null;
}>();

const emit = defineEmits<{
  (e: 'select-notebook', notebook: Notebook): void;
  (e: 'select-note', note: Note | NoteSummary): void;
}>();

const loadNotebooks = async () => {
  const response = await api.getNotebooks();
  // Sort notes in each notebook alphabetically by title
  notebooks.value = response.data.map(nb => ({
    ...nb,
    notes: nb.notes?.sort((a, b) => a.title.localeCompare(b.title))
  }));
};

const isCreating = ref(false);

const createNotebook = async () => {
  if (!newNotebookTitle.value || isCreating.value) return;
  isCreating.value = true;
  try {
    const title = newNotebookTitle.value;
    const response = await api.createNotebook(title);
    newNotebookTitle.value = '';

    // Create an initial note with the same title
    const noteResponse = await api.createNote(response.data.id, {
      title: title,
      content: ''
    });

    await loadNotebooks();

    // Automatically select the newly created note
    if (noteResponse.data) {
      emit('select-note', noteResponse.data);
    } else if (response.data) {
      // Fallback to selecting notebook if note creation failed
      emit('select-notebook', response.data);
    }
  } catch (error) {
    console.error('Failed to create notebook:', error);
  } finally {
    isCreating.value = false;
  }
};

const deleteNotebook = (id: number) => {
  itemToDelete.value = id;
  deleteType.value = 'notebook';
  deleteModalTitle.value = 'Delete Notebook';
  deleteModalMessage.value = 'Are you sure you want to delete this notebook? All notes in it will be permanently deleted.';
  showDeleteModal.value = true;
};

const deleteNote = (id: number) => {
  itemToDelete.value = id;
  deleteType.value = 'note';
  deleteModalTitle.value = 'Delete Note';
  deleteModalMessage.value = 'Are you sure you want to delete this note? This action cannot be undone.';
  showDeleteModal.value = true;
};

const confirmDelete = async () => {
  if (!itemToDelete.value || !deleteType.value) return;

  try {
    if (deleteType.value === 'notebook') {
      await api.deleteNotebook(itemToDelete.value);
    } else {
      await api.deleteNote(itemToDelete.value);
    }
    await loadNotebooks();
  } catch (error) {
    console.error(`Failed to delete ${deleteType.value}:`, error);
  } finally {
    showDeleteModal.value = false;
    itemToDelete.value = null;
    deleteType.value = null;
  }
};

onMounted(loadNotebooks);
</script>

<template>
  <div class="h-full flex flex-col bg-gray-100 border-r border-gray-200 w-64">
    <div class="p-4 border-b border-gray-200">
      <h2 class="text-lg font-bold mb-2">Notebooks</h2>
      <div class="flex">
        <input
          v-model="newNotebookTitle"
          @keyup.enter="createNotebook"
          type="text"
          placeholder="New Notebook..."
          class="flex-1 p-1 border rounded text-sm"
        />
        <button @click="createNotebook" class="ml-2 text-blue-500">+</button>
      </div>
    </div>
    <div class="flex-1 overflow-y-auto">
      <div v-for="nb in notebooks" :key="nb.id" class="p-2">
        <div
          class="font-semibold cursor-pointer hover:bg-gray-200 p-1 rounded flex justify-between items-center group"
          @click="emit('select-notebook', nb)"
        >
          <span class="truncate">{{ nb.title }}</span>
          <button
            @click.stop="deleteNotebook(nb.id)"
            class="text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 px-2"
            title="Delete Notebook"
          >
            ×
          </button>
        </div>
        <div class="pl-4 mt-1">
          <div
            v-for="note in nb.notes"
            :key="note.id"
            class="text-sm cursor-pointer hover:text-blue-600 p-1 flex justify-between items-center group"
            :class="{ 'font-bold text-blue-700 bg-blue-100 rounded': selectedNote?.id === note.id, 'text-gray-600': selectedNote?.id !== note.id }"
            @click="emit('select-note', note)"
          >
            <span class="truncate">📄 {{ note.title }}</span>
            <button
              @click.stop="deleteNote(note.id)"
              class="text-gray-400 hover:text-red-500 opacity-0 group-hover:opacity-100 px-1"
              title="Delete Note"
            >
              ×
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
  <ConfirmationModal
    :isOpen="showDeleteModal"
    :title="deleteModalTitle"
    :message="deleteModalMessage"
    @confirm="confirmDelete"
    @cancel="showDeleteModal = false"
  />
</template>
