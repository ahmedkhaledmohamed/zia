package com.zia.app.data.local.dao;

import android.database.Cursor;
import android.os.CancellationSignal;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import androidx.room.CoroutinesRoom;
import androidx.room.EntityInsertionAdapter;
import androidx.room.RoomDatabase;
import androidx.room.RoomSQLiteQuery;
import androidx.room.SharedSQLiteStatement;
import androidx.room.util.CursorUtil;
import androidx.room.util.DBUtil;
import androidx.sqlite.db.SupportSQLiteStatement;
import com.zia.app.data.local.entity.CachedGrocerySession;
import java.lang.Class;
import java.lang.Exception;
import java.lang.Integer;
import java.lang.Object;
import java.lang.Override;
import java.lang.String;
import java.lang.SuppressWarnings;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.Callable;
import javax.annotation.processing.Generated;
import kotlin.Unit;
import kotlin.coroutines.Continuation;

@Generated("androidx.room.RoomProcessor")
@SuppressWarnings({"unchecked", "deprecation"})
public final class GrocerySessionDao_Impl implements GrocerySessionDao {
  private final RoomDatabase __db;

  private final EntityInsertionAdapter<CachedGrocerySession> __insertionAdapterOfCachedGrocerySession;

  private final SharedSQLiteStatement __preparedStmtOfDeleteAll;

  public GrocerySessionDao_Impl(@NonNull final RoomDatabase __db) {
    this.__db = __db;
    this.__insertionAdapterOfCachedGrocerySession = new EntityInsertionAdapter<CachedGrocerySession>(__db) {
      @Override
      @NonNull
      protected String createQuery() {
        return "INSERT OR REPLACE INTO `cached_grocery_sessions` (`id`,`status`,`itemsJson`,`itemsTotal`,`itemsChecked`,`cachedAt`) VALUES (?,?,?,?,?,?)";
      }

      @Override
      protected void bind(@NonNull final SupportSQLiteStatement statement,
          @NonNull final CachedGrocerySession entity) {
        statement.bindLong(1, entity.getId());
        statement.bindString(2, entity.getStatus());
        if (entity.getItemsJson() == null) {
          statement.bindNull(3);
        } else {
          statement.bindString(3, entity.getItemsJson());
        }
        if (entity.getItemsTotal() == null) {
          statement.bindNull(4);
        } else {
          statement.bindLong(4, entity.getItemsTotal());
        }
        if (entity.getItemsChecked() == null) {
          statement.bindNull(5);
        } else {
          statement.bindLong(5, entity.getItemsChecked());
        }
        statement.bindLong(6, entity.getCachedAt());
      }
    };
    this.__preparedStmtOfDeleteAll = new SharedSQLiteStatement(__db) {
      @Override
      @NonNull
      public String createQuery() {
        final String _query = "DELETE FROM cached_grocery_sessions";
        return _query;
      }
    };
  }

  @Override
  public Object insert(final CachedGrocerySession session,
      final Continuation<? super Unit> $completion) {
    return CoroutinesRoom.execute(__db, true, new Callable<Unit>() {
      @Override
      @NonNull
      public Unit call() throws Exception {
        __db.beginTransaction();
        try {
          __insertionAdapterOfCachedGrocerySession.insert(session);
          __db.setTransactionSuccessful();
          return Unit.INSTANCE;
        } finally {
          __db.endTransaction();
        }
      }
    }, $completion);
  }

  @Override
  public Object deleteAll(final Continuation<? super Unit> $completion) {
    return CoroutinesRoom.execute(__db, true, new Callable<Unit>() {
      @Override
      @NonNull
      public Unit call() throws Exception {
        final SupportSQLiteStatement _stmt = __preparedStmtOfDeleteAll.acquire();
        try {
          __db.beginTransaction();
          try {
            _stmt.executeUpdateDelete();
            __db.setTransactionSuccessful();
            return Unit.INSTANCE;
          } finally {
            __db.endTransaction();
          }
        } finally {
          __preparedStmtOfDeleteAll.release(_stmt);
        }
      }
    }, $completion);
  }

  @Override
  public Object getActive(final Continuation<? super CachedGrocerySession> $completion) {
    final String _sql = "SELECT * FROM cached_grocery_sessions WHERE status = 'active' LIMIT 1";
    final RoomSQLiteQuery _statement = RoomSQLiteQuery.acquire(_sql, 0);
    final CancellationSignal _cancellationSignal = DBUtil.createCancellationSignal();
    return CoroutinesRoom.execute(__db, false, _cancellationSignal, new Callable<CachedGrocerySession>() {
      @Override
      @Nullable
      public CachedGrocerySession call() throws Exception {
        final Cursor _cursor = DBUtil.query(__db, _statement, false, null);
        try {
          final int _cursorIndexOfId = CursorUtil.getColumnIndexOrThrow(_cursor, "id");
          final int _cursorIndexOfStatus = CursorUtil.getColumnIndexOrThrow(_cursor, "status");
          final int _cursorIndexOfItemsJson = CursorUtil.getColumnIndexOrThrow(_cursor, "itemsJson");
          final int _cursorIndexOfItemsTotal = CursorUtil.getColumnIndexOrThrow(_cursor, "itemsTotal");
          final int _cursorIndexOfItemsChecked = CursorUtil.getColumnIndexOrThrow(_cursor, "itemsChecked");
          final int _cursorIndexOfCachedAt = CursorUtil.getColumnIndexOrThrow(_cursor, "cachedAt");
          final CachedGrocerySession _result;
          if (_cursor.moveToFirst()) {
            final int _tmpId;
            _tmpId = _cursor.getInt(_cursorIndexOfId);
            final String _tmpStatus;
            _tmpStatus = _cursor.getString(_cursorIndexOfStatus);
            final String _tmpItemsJson;
            if (_cursor.isNull(_cursorIndexOfItemsJson)) {
              _tmpItemsJson = null;
            } else {
              _tmpItemsJson = _cursor.getString(_cursorIndexOfItemsJson);
            }
            final Integer _tmpItemsTotal;
            if (_cursor.isNull(_cursorIndexOfItemsTotal)) {
              _tmpItemsTotal = null;
            } else {
              _tmpItemsTotal = _cursor.getInt(_cursorIndexOfItemsTotal);
            }
            final Integer _tmpItemsChecked;
            if (_cursor.isNull(_cursorIndexOfItemsChecked)) {
              _tmpItemsChecked = null;
            } else {
              _tmpItemsChecked = _cursor.getInt(_cursorIndexOfItemsChecked);
            }
            final long _tmpCachedAt;
            _tmpCachedAt = _cursor.getLong(_cursorIndexOfCachedAt);
            _result = new CachedGrocerySession(_tmpId,_tmpStatus,_tmpItemsJson,_tmpItemsTotal,_tmpItemsChecked,_tmpCachedAt);
          } else {
            _result = null;
          }
          return _result;
        } finally {
          _cursor.close();
          _statement.release();
        }
      }
    }, $completion);
  }

  @NonNull
  public static List<Class<?>> getRequiredConverters() {
    return Collections.emptyList();
  }
}
