import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../state/app_state.dart';
import '../theme/app_theme.dart';

class TaskCompletionScreen extends StatelessWidget {
  const TaskCompletionScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final completed = context.watch<AppState>().tasks.where((t) => t.status == 'completed').toList();

    return Scaffold(
      appBar: AppBar(title: const Text('Completed Tasks')),
      body: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: completed.length,
        itemBuilder: (_, i) {
          final t = completed[i];
          return Card(
            child: ListTile(
              leading: const Icon(Icons.check_circle, color: AppTheme.successGreen),
              title: Text(t.title),
              subtitle: Text('${t.shopName} · ${t.items.join(', ')}'),
            ),
          );
        },
      ),
    );
  }
}
