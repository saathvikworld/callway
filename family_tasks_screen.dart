import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class FamilyTasksScreen extends StatefulWidget {
  const FamilyTasksScreen({super.key});

  @override
  State<FamilyTasksScreen> createState() => _FamilyTasksScreenState();
}

class _FamilyTasksScreenState extends State<FamilyTasksScreen> {
  final _groupNameCtrl = TextEditingController();
  final _inviteCtrl = TextEditingController();

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final fam = state.family;
    final shared = state.tasks.where((t) => t.isFamilyShared).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Family Task Sharing')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: fam == null
                  ? Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        const Text('Connect With Family', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                        const SizedBox(height: 10),
                        TextField(controller: _groupNameCtrl, decoration: const InputDecoration(labelText: 'New Family Group Name')),
                        const SizedBox(height: 8),
                        ElevatedButton(
                          onPressed: () => state.createFamily(_groupNameCtrl.text.trim()),
                          child: const Text('Create Family Group'),
                        ),
                        const Divider(height: 24),
                        TextField(controller: _inviteCtrl, decoration: const InputDecoration(labelText: 'Invite Code (e.g. HOME2026)')),
                        const SizedBox(height: 8),
                        OutlinedButton(
                          onPressed: () => state.joinFamily(_inviteCtrl.text.trim()),
                          child: const Text('Join Family Group'),
                        ),
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${fam['name']} (Code: ${fam['invite_code']})',
                            style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold, color: AppTheme.cyanAccent)),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 8,
                          children: (fam['members'] as List)
                              .map((m) => Chip(label: Text('${m['name']} (${m['family_role']})')))
                              .toList(),
                        ),
                      ],
                    ),
            ),
          ),
          const SizedBox(height: 12),
          ...shared.map(
            (t) => Card(
              child: ListTile(
                title: Text(t.title, style: const TextStyle(fontWeight: FontWeight.bold)),
                subtitle: Text('From ${t.createdByName} · ${t.shopName}\nItems: ${t.items.join(', ')}'),
                isThreeLine: true,
                trailing: Chip(label: Text(t.status)),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
