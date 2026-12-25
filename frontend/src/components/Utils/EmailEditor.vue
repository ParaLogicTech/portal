<template>
	<Editor v-model="model" :extensions="extensions" :editable="!read_only">
		<div class="border border-gray-300 rounded">
			<EditorFixedMenu
				v-if="!read_only"
				class="flex-wrap p-1 border-b border-gray-300"
				:items="menu_items"
			/>
			<EditorContent
				class="px-3 py-2 min-h-[120px] max-h-[40vh] overflow-y-auto [&_strong]:!text-inherit"
				:class="{'[&_p]:!my-0': tight_lines}"
				role="textbox"
				aria-label="Message"
				aria-multiline="true"
				:aria-readonly="read_only"
			/>
		</div>
	</Editor>
</template>

<script>
import {Extension} from "@tiptap/core";
import {TextStyleKit} from "@tiptap/extension-text-style";
import {
	Bold,
	BulletList,
	Editor,
	EditorContent,
	EditorFixedMenu,
	HeadingGroup,
	InsertLink,
	Italic,
	OrderedList,
	RichTextKit,
	Separator,
} from "frappe-ui/editor";

const Underline = {
	label: "Underline",
	icon: "lucide-underline",
	action: editor => editor.chain().focus().toggleUnderline().run(),
	isActive: editor => editor.isActive("underline"),
};

// Keeps the look that a template gives its paragraphs and tables, which the editor would drop
const KeepTemplateStyles = Extension.create({
	name: "keepTemplateStyles",
	addGlobalAttributes() {
		return [
			{
				types: ["paragraph", "heading", "table", "tableRow", "tableCell", "tableHeader"],
				attributes: {style: {default: null}},
			},
			{
				types: ["table"],
				attributes: {
					border: {default: null},
					cellpadding: {default: null},
					cellspacing: {default: null},
					width: {default: null},
				},
			},
		];
	},
});

const ClearFormatting = {
	label: "Clear Formatting",
	icon: "lucide-remove-formatting",
	action: editor => editor.chain().focus().unsetAllMarks().clearNodes().run(),
};

export default {
	name: "EmailEditor",

	components: {Editor, EditorContent, EditorFixedMenu},

	props: {
		modelValue: String,
		read_only: Boolean,
		tight_lines: Boolean,
	},

	created() {
		this.menu_items = [
			HeadingGroup,
			Separator,
			Bold,
			Italic,
			Underline,
			InsertLink,
			Separator,
			OrderedList,
			BulletList,
			Separator,
			ClearFormatting,
		];

		this.extensions = [
			RichTextKit.configure({
				imageGroup: false,
				imageViewer: false,
				video: false,
				attachment: false,
				emoji: false,
				mention: false,
				tag: false,
				taskList: false,
				iframe: false,
				slashCommands: false,
				typography: false,
				// These two use CSS variables, which emails don't have
				color: false,
				highlight: false,
			}),
			TextStyleKit,
			KeepTemplateStyles,
		];
	},

	computed: {
		model: {
			get() {
				return this.modelValue;
			},
			set(value) {
				// The editor also sends an update when it becomes read only
				if (!this.read_only) {
					this.$emit("update:modelValue", value);
				}
			},
		},
	},
};
</script>
