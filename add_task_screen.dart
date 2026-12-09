import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class AddTaskScreen extends StatefulWidget {
  const AddTaskScreen({super.key});

  @override
  State<AddTaskScreen> createState() => _AddTaskScreenState();
}

class _AddTaskScreenState extends State<AddTaskScreen> {
  final _titleCtrl = TextEditingController();
  final _itemsCtrl = TextEditingController();
  final _notesCtrl = TextEditingController();
  final _distCtrl = TextEditingController(text: '300');
  String? _selectedShopId;
  String? _assignedTo;
  bool _saving = false;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    _selectedShopId ??= state.shops.isNotEmpty ? state.shops.first.id : null;
    _assignedTo ??= state.user?.id;

    final members = List<Map<String, dynamic>>.from(state.family?['members'] ?? []);

    return Scaffold(
      appBar: AppBar(title: const Text('Add Location Task')),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextField(controller: _titleCtrl, decoration: const InputDecoration(labelText: 'Task Title')),
                const SizedBox(height: 12),
                TextField(
                  controller: _itemsCtrl,
                  decoration: const InputDecoration(labelText: 'Items (comma separated)'),
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  value: _selectedShopId,
                  items: state.shops
                      .map((s) => DropdownMenuItem(value: s.id, child: Text('${s.name} (${s.category})')))
                      .toList(),
                  onChanged: (v) => setState(() => _selectedShopId = v),
                  decoration: const InputDecoration(labelText: 'Select Shop'),
                ),
                const SizedBox(height: 12),
                if (members.isNotEmpty)
                  DropdownButtonFormField<String>(
                    value: _assignedTo,
                    items: members
                        .map((m) => DropdownMenuItem<String>(
                              value: m['id'] as String,
                              child: Text('${m['name']} (${m['family_role']})'),
                            ))
                        .toList(),
                    onChanged: (v) => setState(() => _assignedTo = v),
                    decoration: const InputDecoration(labelText: 'Assign To'),
                  ),
                const SizedBox(height: 12),
                TextField(
                  controller: _distCtrl,
                  keyboardType: TextInputType.number,
                  decoration: const InputDecoration(labelText: 'Reminder Distance (metres)'),
                ),
                const SizedBox(height: 12),
                TextField(controller: _notesCtrl, decoration: const InputDecoration(labelText: 'Notes')),
                const SizedBox(height: 18),
                ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: AppTheme.cyanAccent,
                    foregroundColor: AppTheme.deepNavy,
                    padding: const EdgeInsets.symmetric(vertical: 14),
                  ),
                  onPressed: _saving || _selectedShopId == null
                      ? null
                      : () async {
                          setState(() => _saving = true);
                          try {
                            final items = _itemsCtrl.text
                                .split(',')
                                .map((e) => e.trim())
                                .where((e) => e.isNotEmpty)
                                .toList();
                            await state.createTask(
                              title: _titleCtrl.text.trim(),
                              items: items,
                              shopId: _selectedShopId!,
                              assignedTo: _assignedTo,
                              reminderDistanceM: int.tryParse(_distCtrl.text) ?? 300,
                              notes: _notesCtrl.text.trim(),
                            );
                            if (mounted) Navigator.pop(context);
                          } finally {
                            if (mounted) setState(() => _saving = false);
                          }
                        },
                  child: Text(_saving ? 'Saving...' : 'Save Task'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
