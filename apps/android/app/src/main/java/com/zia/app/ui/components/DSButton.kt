package com.zia.app.ui.components

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.zia.app.ui.theme.DS

enum class DSButtonStyle { Primary, Secondary, Ghost }

@Composable
fun DSButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    style: DSButtonStyle = DSButtonStyle.Primary,
    enabled: Boolean = true,
    isLoading: Boolean = false
) {
    when (style) {
        DSButtonStyle.Primary -> Button(
            onClick = onClick,
            modifier = modifier.fillMaxWidth().height(52.dp),
            enabled = enabled && !isLoading,
            colors = ButtonDefaults.buttonColors(containerColor = DS.Colors.primaryButton),
            shape = RoundedCornerShape(DS.Radius.md)
        ) {
            if (isLoading) {
                CircularProgressIndicator(
                    modifier = Modifier.height(20.dp),
                    strokeWidth = 2.dp,
                    color = Color.White
                )
            } else {
                Text(text, style = DS.Typography.labelLarge)
            }
        }
        DSButtonStyle.Secondary -> OutlinedButton(
            onClick = onClick,
            modifier = modifier.fillMaxWidth().height(52.dp),
            enabled = enabled && !isLoading,
            shape = RoundedCornerShape(DS.Radius.md)
        ) {
            Text(text, style = DS.Typography.labelLarge, color = DS.Colors.primaryButton)
        }
        DSButtonStyle.Ghost -> TextButton(
            onClick = onClick,
            modifier = modifier,
            enabled = enabled && !isLoading
        ) {
            Text(text, style = DS.Typography.labelLarge, color = DS.Colors.textSecondary)
        }
    }
}
