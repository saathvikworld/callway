import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class PersonalTasksScreen extends StatelessWidget {
  const PersonalTasksScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final personal = state.tasks.where((t) => !t.isFamilyShared).toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Personal Tasks')),
      floatingActionButton: FloatingActionButton(
        backgroundColor: AppTheme.cyanAccent,
        foregroundColor: AppTheme.deepNavy,
        onPressed: () => Navigator.pushNamed(context, '/add-task'),
        child: const Icon(Icons.add),
      ),
      body: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: personal.length,
        itemBuilder: (_, i) {
          final t = personal[i];
          return Card(
            child: ListTile(
              title: Text(t.title, style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${t.shopName} · ${t.items.join(', ')}\nStatus: ${t.status}'),
              isThreeLine: true,
              trailing: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  IconButton(
                    icon: Icon(
                      t.status == 'completed' ? Icons.replay : Icons.check_circle,
                      color: AppTheme.successGreen,
                    ),
                    onPressed: () => state.toggleTaskStatus(t.id, t.status == 'completed' ? 'pending' : 'completed'),
                  ),
                  IconButton(
                    icon: const Icon(Icons.delete_outline, color: AppTheme.dangerRed),
                    onPressed: () => state.deleteTask(t.id),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
